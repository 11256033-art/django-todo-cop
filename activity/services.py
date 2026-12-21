"""Activity App 的商業邏輯：建立／取消指派時同步寫入操作紀錄。"""

from django.db import transaction

from .models import ActivityLog, Assignment


def _username(user):
    return user.get_username() if user else '系統'


@transaction.atomic
def create_assignment(*, card_id, card_title, assignee, assigned_by, note=''):
    assignment = Assignment.objects.create(
        card_id=card_id,
        card_title=card_title,
        assignee=assignee,
        assigned_by=assigned_by,
        note=note,
    )
    detail = f'指派給 {_username(assignee)}'
    if note:
        detail = f'{detail}：{note}'
    ActivityLog.objects.create(
        actor=assigned_by,
        action=ActivityLog.Action.ASSIGN,
        card_id=card_id,
        card_title=card_title,
        detail=detail,
    )
    return assignment


@transaction.atomic
def unassign_assignment(assignment, *, actor):
    """取消指派；若已取消則不重複寫入紀錄並回傳 None。"""
    if not assignment.is_active:
        return None
    assignment.is_active = False
    assignment.save(update_fields=['is_active', 'updated_at'])
    return ActivityLog.objects.create(
        actor=actor,
        action=ActivityLog.Action.UNASSIGN,
        card_id=assignment.card_id,
        card_title=assignment.card_title,
        detail=f'取消指派 {_username(assignment.assignee)}',
    )
