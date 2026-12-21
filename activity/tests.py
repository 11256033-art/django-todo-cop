from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .forms import ActivityLogForm, AssignmentForm, UnassignForm
from .models import ActivityLog, Assignment
from .services import create_assignment, unassign_assignment

User = get_user_model()


class ActivityTestDataMixin:
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user(
            username='alice',
            password='test-pass-123',
        )
        cls.bob = User.objects.create_user(
            username='bob',
            password='test-pass-123',
        )
        cls.carol = User.objects.create_user(
            username='carol',
            password='test-pass-123',
        )


class ActivityModelTests(ActivityTestDataMixin, TestCase):
    def test_assignment_str_and_defaults(self):
        assignment = create_assignment(
            card_id=1,
            card_title='設計首頁',
            assignee=self.alice,
            assigned_by=self.bob,
            note='負責切版',
        )
        self.assertTrue(assignment.is_active)
        self.assertEqual(str(assignment), '設計首頁 → alice')

    def test_only_one_active_assignment_per_card_and_assignee(self):
        create_assignment(
            card_id=1,
            card_title='設計首頁',
            assignee=self.alice,
            assigned_by=self.bob,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Assignment.objects.create(
                    card_id=1,
                    card_title='設計首頁',
                    assignee=self.alice,
                    assigned_by=self.bob,
                )

        # 取消後可以重新指派同一人
        Assignment.objects.filter(card_id=1, assignee=self.alice).update(
            is_active=False
        )
        reassigned = Assignment.objects.create(
            card_id=1,
            card_title='設計首頁',
            assignee=self.alice,
            assigned_by=self.bob,
        )
        self.assertTrue(reassigned.is_active)

    def test_different_assignees_can_share_a_card(self):
        Assignment.objects.create(
            card_id=1,
            card_title='設計首頁',
            assignee=self.alice,
            assigned_by=self.bob,
        )
        other = Assignment.objects.create(
            card_id=1,
            card_title='設計首頁',
            assignee=self.carol,
            assigned_by=self.bob,
        )
        self.assertTrue(other.is_active)

    def test_activity_log_card_display_variants(self):
        both = ActivityLog(card_id=1, card_title='設計首頁')
        title_only = ActivityLog(card_title='只有標題')
        id_only = ActivityLog(card_id=7)
        neither = ActivityLog()
        self.assertEqual(both.card_display, '設計首頁 (#1)')
        self.assertEqual(title_only.card_display, '只有標題')
        self.assertEqual(id_only.card_display, '#7')
        self.assertEqual(neither.card_display, '—')

    def test_activity_log_str_shows_action_and_card(self):
        log = ActivityLog(
            action=ActivityLog.Action.ASSIGN,
            card_id=1,
            card_title='設計首頁',
        )
        self.assertEqual(str(log), '指派成員 - 設計首頁 (#1)')

    def test_create_assignment_service_writes_log(self):
        assignment = create_assignment(
            card_id=3,
            card_title='登入頁',
            assignee=self.alice,
            assigned_by=self.bob,
            note='協助除錯',
        )
        log = ActivityLog.objects.get()
        self.assertEqual(log.actor, self.bob)
        self.assertEqual(log.action, ActivityLog.Action.ASSIGN)
        self.assertEqual(log.card_id, 3)
        self.assertEqual(log.card_title, '登入頁')
        self.assertEqual(log.detail, '指派給 alice：協助除錯')
        self.assertEqual(log.card_display, assignment.card_title + ' (#3)')

    def test_unassign_service_writes_log_once(self):
        assignment = create_assignment(
            card_id=2,
            card_title='購物車',
            assignee=self.alice,
            assigned_by=self.bob,
        )
        log = unassign_assignment(assignment, actor=self.carol)
        assignment.refresh_from_db()
        self.assertFalse(assignment.is_active)
        self.assertIsNotNone(log)
        self.assertEqual(log.action, ActivityLog.Action.UNASSIGN)
        self.assertEqual(log.actor, self.carol)
        self.assertEqual(log.detail, '取消指派 alice')

        total_logs = ActivityLog.objects.count()
        self.assertIsNone(unassign_assignment(assignment, actor=self.carol))
        self.assertEqual(ActivityLog.objects.count(), total_logs)

    def test_models_are_registered_in_admin(self):
        self.assertIn(Assignment, admin.site._registry)
        self.assertIn(ActivityLog, admin.site._registry)


class ActivityFormTests(ActivityTestDataMixin, TestCase):
    def test_assignment_form_rejects_duplicate_active_assignment(self):
        Assignment.objects.create(
            card_id=1,
            card_title='設計首頁',
            assignee=self.alice,
            assigned_by=self.bob,
        )
        form = AssignmentForm(
            data={
                'card_id': 1,
                'card_title': '設計首頁',
                'assignee': self.alice.pk,
                'assigned_by': self.bob.pk,
                'note': '',
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn('assignee', form.errors)
        self.assertIn('已經被指派到卡片 #1', form.errors['assignee'][0])

    def test_assignment_form_allows_after_previous_unassigned(self):
        Assignment.objects.create(
            card_id=1,
            card_title='舊任務',
            assignee=self.alice,
            assigned_by=self.bob,
            is_active=False,
        )
        form = AssignmentForm(
            data={
                'card_id': 1,
                'card_title': '新任務',
                'assignee': self.alice.pk,
                'assigned_by': self.bob.pk,
                'note': '',
            }
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_assignment_form_rejects_zero_card_id(self):
        form = AssignmentForm(
            data={
                'card_id': 0,
                'card_title': '設計首頁',
                'assignee': self.alice.pk,
                'assigned_by': self.bob.pk,
                'note': '',
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn('card_id', form.errors)

    def test_unassign_form_requires_active_actor(self):
        form = UnassignForm(data={'actor': ''})
        self.assertFalse(form.is_valid())
        self.assertIn('actor', form.errors)

    def test_log_form_allows_system_actor(self):
        form = ActivityLogForm(
            data={
                'action': ActivityLog.Action.OTHER,
                'actor': '',
                'card_id': '',
                'card_title': '',
                'detail': '例行備份',
            }
        )
        self.assertTrue(form.is_valid(), form.errors)


class ActivityViewTests(ActivityTestDataMixin, TestCase):
    def test_index_renders_dashboard_with_counts(self):
        create_assignment(
            card_id=1,
            card_title='設計首頁',
            assignee=self.alice,
            assigned_by=self.bob,
            note='負責切版',
        )
        response = self.client.get(reverse('activity:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '成員指派與操作紀錄')
        self.assertContains(response, '設計首頁')
        self.assertContains(response, '指派成員')
        self.assertEqual(response.context['member_count'], 3)
        self.assertEqual(response.context['active_assignment_count'], 1)
        self.assertEqual(response.context['log_count'], 1)
        self.assertContains(response, 'href="%s"' % reverse('activity:assignment_create'))

    def test_assignment_list_filters_by_status_and_query(self):
        Assignment.objects.create(
            card_id=10,
            card_title='進行中任務',
            assignee=self.alice,
            assigned_by=self.bob,
        )
        Assignment.objects.create(
            card_id=11,
            card_title='已完成任務',
            assignee=self.carol,
            assigned_by=self.bob,
            is_active=False,
        )
        Assignment.objects.create(
            card_id=42,
            card_title='特殊卡片',
            assignee=self.alice,
            assigned_by=self.bob,
        )

        url = reverse('activity:assignment_list')
        response = self.client.get(url)
        self.assertContains(response, '進行中任務')
        self.assertContains(response, '特殊卡片')
        self.assertNotContains(response, '已完成任務')

        response = self.client.get(url, {'status': 'inactive'})
        self.assertContains(response, '已完成任務')
        self.assertNotContains(response, '進行中任務')

        response = self.client.get(url, {'status': 'all'})
        self.assertContains(response, '已完成任務')
        self.assertContains(response, '進行中任務')

        response = self.client.get(url, {'status': 'all', 'q': 'carol'})
        self.assertContains(response, '已完成任務')
        self.assertNotContains(response, '進行中任務')

        response = self.client.get(url, {'status': 'all', 'q': '42'})
        self.assertContains(response, '特殊卡片')
        self.assertNotContains(response, '進行中任務')

    def test_assignment_list_paginates(self):
        for i in range(1, 17):
            Assignment.objects.create(
                card_id=i,
                card_title=f'卡片{i:02d}',
                assignee=self.alice,
                assigned_by=self.bob,
            )
        url = reverse('activity:assignment_list')
        response = self.client.get(url)
        self.assertEqual(response.context['page_obj'].paginator.count, 16)
        self.assertContains(response, '卡片16')
        self.assertNotContains(response, '卡片01')

        response = self.client.get(url, {'page': 2})
        self.assertContains(response, '卡片01')

    def test_assignment_create_get(self):
        response = self.client.get(reverse('activity:assignment_create'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '新增成員指派')
        self.assertContains(response, 'name="card_title"')

    def test_assignment_create_post_creates_assignment_and_log(self):
        url = reverse('activity:assignment_create')
        response = self.client.post(
            url,
            {
                'card_id': 1,
                'card_title': '設計首頁',
                'assignee': self.alice.pk,
                'assigned_by': self.bob.pk,
                'note': '負責切版',
            },
        )
        self.assertRedirects(response, reverse('activity:assignment_list'))
        assignment = Assignment.objects.get()
        self.assertTrue(assignment.is_active)
        self.assertEqual(assignment.assignee, self.alice)
        self.assertEqual(assignment.assigned_by, self.bob)
        self.assertEqual(assignment.note, '負責切版')

        log = ActivityLog.objects.get()
        self.assertEqual(log.action, ActivityLog.Action.ASSIGN)
        self.assertEqual(log.actor, self.bob)
        self.assertEqual(log.card_id, 1)
        self.assertEqual(log.detail, '指派給 alice：負責切版')

    def test_assignment_create_duplicate_rejected(self):
        Assignment.objects.create(
            card_id=1,
            card_title='設計首頁',
            assignee=self.alice,
            assigned_by=self.bob,
        )
        response = self.client.post(
            reverse('activity:assignment_create'),
            {
                'card_id': 1,
                'card_title': '設計首頁',
                'assignee': self.alice.pk,
                'assigned_by': self.bob.pk,
                'note': '',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '已經被指派到卡片 #1')
        self.assertEqual(Assignment.objects.count(), 1)
        self.assertEqual(ActivityLog.objects.count(), 0)

    def test_assignment_create_after_unassign_allowed(self):
        Assignment.objects.create(
            card_id=1,
            card_title='設計首頁',
            assignee=self.alice,
            assigned_by=self.bob,
            is_active=False,
        )
        response = self.client.post(
            reverse('activity:assignment_create'),
            {
                'card_id': 1,
                'card_title': '設計首頁',
                'assignee': self.alice.pk,
                'assigned_by': self.bob.pk,
                'note': '',
            },
        )
        self.assertRedirects(response, reverse('activity:assignment_list'))
        self.assertEqual(
            Assignment.objects.filter(is_active=True).count(),
            1,
        )
        self.assertEqual(ActivityLog.objects.filter(action='assign').count(), 1)

    def test_unassign_get_and_post(self):
        assignment = create_assignment(
            card_id=1,
            card_title='設計首頁',
            assignee=self.alice,
            assigned_by=self.bob,
            note='負責切版',
        )
        url = reverse('activity:assignment_unassign', args=[assignment.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '確認取消指派')
        self.assertContains(response, '設計首頁')
        assignment.refresh_from_db()
        self.assertTrue(assignment.is_active)

        response = self.client.post(url, {'actor': self.carol.pk})
        self.assertRedirects(response, reverse('activity:assignment_list'))
        assignment.refresh_from_db()
        self.assertFalse(assignment.is_active)
        self.assertEqual(ActivityLog.objects.count(), 2)
        log = ActivityLog.objects.filter(action=ActivityLog.Action.UNASSIGN).get()
        self.assertEqual(log.actor, self.carol)
        self.assertEqual(log.detail, '取消指派 alice')

    def test_unassign_inactive_redirects_without_new_log(self):
        assignment = Assignment.objects.create(
            card_id=1,
            card_title='設計首頁',
            assignee=self.alice,
            assigned_by=self.bob,
            is_active=False,
        )
        url = reverse('activity:assignment_unassign', args=[assignment.pk])
        response = self.client.post(url, {'actor': self.carol.pk})
        self.assertRedirects(response, reverse('activity:assignment_list'))
        self.assertEqual(ActivityLog.objects.count(), 0)

    def test_unassign_post_requires_actor(self):
        assignment = create_assignment(
            card_id=1,
            card_title='設計首頁',
            assignee=self.alice,
            assigned_by=self.bob,
        )
        url = reverse('activity:assignment_unassign', args=[assignment.pk])
        response = self.client.post(url, {'actor': ''})
        self.assertEqual(response.status_code, 200)
        assignment.refresh_from_db()
        self.assertTrue(assignment.is_active)
        self.assertEqual(ActivityLog.objects.count(), 1)

    def test_log_list_filters(self):
        ActivityLog.objects.create(
            actor=self.alice,
            action=ActivityLog.Action.ASSIGN,
            card_id=1,
            card_title='設計首頁',
            detail='指派給 alice',
        )
        ActivityLog.objects.create(
            actor=self.bob,
            action=ActivityLog.Action.CARD_MOVE,
            card_id=2,
            card_title='購物車',
            detail='從待辦移到進行中',
        )
        ActivityLog.objects.create(
            actor=None,
            action=ActivityLog.Action.OTHER,
            detail='系統備份完成',
        )
        url = reverse('activity:log_list')

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].paginator.count, 3)
        self.assertContains(response, '設計首頁')
        self.assertContains(response, '購物車')
        self.assertContains(response, '系統備份完成')
        self.assertContains(response, '系統')

        response = self.client.get(url, {'action': 'card_move'})
        self.assertContains(response, '購物車')
        self.assertNotContains(response, '設計首頁')

        response = self.client.get(url, {'actor': self.alice.pk})
        self.assertContains(response, '設計首頁')
        self.assertNotContains(response, '購物車')

        response = self.client.get(url, {'q': '備份'})
        self.assertContains(response, '系統備份完成')
        self.assertNotContains(response, '設計首頁')

        response = self.client.get(url, {'q': '2'})
        self.assertContains(response, '購物車')
        self.assertNotContains(response, '設計首頁')

    def test_log_list_handles_invalid_filters(self):
        ActivityLog.objects.create(
            actor=self.alice,
            action=ActivityLog.Action.OTHER,
            detail='測試紀錄',
        )
        response = self.client.get(
            reverse('activity:log_list'),
            {'action': 'unknown', 'actor': 'abc', 'page': 'not-a-number'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '測試紀錄')

    def test_log_list_pagination_preserves_filters(self):
        for i in range(1, 22):
            ActivityLog.objects.create(
                actor=self.alice,
                action=ActivityLog.Action.CARD_MOVE,
                card_id=i,
                card_title=f'移動紀錄{i:02d}',
                detail='移動卡片',
            )
        ActivityLog.objects.create(
            actor=self.bob,
            action=ActivityLog.Action.ASSIGN,
            card_id=99,
            card_title='不應出現在篩選結果',
            detail='指派',
        )
        url = reverse('activity:log_list')
        response = self.client.get(url, {'action': 'card_move'})
        self.assertEqual(response.context['page_obj'].paginator.count, 21)
        self.assertContains(response, 'action=card_move')
        self.assertNotContains(response, '不應出現在篩選結果')

        response = self.client.get(url, {'action': 'card_move', 'page': 2})
        self.assertEqual(response.context['page_obj'].number, 2)
        self.assertContains(response, '移動紀錄01')
        self.assertNotContains(response, '不應出現在篩選結果')

    def test_log_create_get_and_post(self):
        url = reverse('activity:log_create')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '新增操作紀錄')

        response = self.client.post(
            url,
            {
                'action': ActivityLog.Action.CARD_UPDATE,
                'actor': self.alice.pk,
                'card_id': 5,
                'card_title': '新卡片',
                'detail': '更新卡片描述',
            },
        )
        self.assertRedirects(response, reverse('activity:log_list'))
        log = ActivityLog.objects.get()
        self.assertEqual(log.action, ActivityLog.Action.CARD_UPDATE)
        self.assertEqual(log.actor, self.alice)
        self.assertEqual(log.card_id, 5)
        self.assertEqual(log.card_title, '新卡片')
        self.assertEqual(log.detail, '更新卡片描述')

    def test_log_create_allows_system_actor(self):
        response = self.client.post(
            reverse('activity:log_create'),
            {
                'action': ActivityLog.Action.OTHER,
                'actor': '',
                'card_id': '',
                'card_title': '',
                'detail': '例行備份',
            },
        )
        self.assertRedirects(response, reverse('activity:log_list'))
        log = ActivityLog.objects.get()
        self.assertIsNone(log.actor)
        self.assertEqual(log.detail, '例行備份')

    def test_log_create_rejects_zero_card_id(self):
        response = self.client.post(
            reverse('activity:log_create'),
            {
                'action': ActivityLog.Action.OTHER,
                'actor': self.alice.pk,
                'card_id': 0,
                'card_title': '',
                'detail': '',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '卡片 ID 必須是大於 0 的整數。')
        self.assertEqual(ActivityLog.objects.count(), 0)


class ActivityEmptyStateTests(TestCase):
    def test_index_and_create_show_hints_without_users(self):
        response = self.client.get(reverse('activity:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '目前還沒有任何成員帳號')

        response = self.client.get(reverse('activity:assignment_create'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '尚無成員帳號')
