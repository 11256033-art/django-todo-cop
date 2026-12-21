from django.conf import settings
from django.db import models


class Assignment(models.Model):
    """將成員指派到卡片；卡片目前以 card_id / card_title 鬆散關聯。

    boards.Card 尚未合併進 main 前，依 AGENTS.md 不建立跨 App ForeignKey；
    待 boards 合併後再評估改成正式關聯。
    """

    card_id = models.PositiveIntegerField(
        '卡片 ID',
        help_text='對應 boards.Card 的主鍵，例如：1。',
    )
    card_title = models.CharField('卡片標題', max_length=200)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='card_assignments',
        verbose_name='指派對象',
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_assignments',
        verbose_name='指派者',
    )
    note = models.TextField('備註', blank=True)
    is_active = models.BooleanField('指派中', default=True)
    created_at = models.DateTimeField('建立時間', auto_now_add=True)
    updated_at = models.DateTimeField('更新時間', auto_now=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        verbose_name = '成員指派'
        verbose_name_plural = '成員指派'
        constraints = [
            models.UniqueConstraint(
                fields=['card_id', 'assignee'],
                condition=models.Q(is_active=True),
                name='unique_active_assignment_per_card_assignee',
            ),
        ]
        indexes = [
            models.Index(fields=['card_id', 'is_active']),
        ]

    def __str__(self):
        return f'{self.card_title} → {self.assignee}'


class ActivityLog(models.Model):
    """操作紀錄（Activity Log）。"""

    class Action(models.TextChoices):
        ASSIGN = 'assign', '指派成員'
        UNASSIGN = 'unassign', '取消指派'
        CARD_CREATE = 'card_create', '新增卡片'
        CARD_UPDATE = 'card_update', '更新卡片'
        CARD_MOVE = 'card_move', '移動卡片'
        CARD_DELETE = 'card_delete', '刪除卡片'
        OTHER = 'other', '其他'

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activity_logs',
        verbose_name='操作人',
        help_text='留空表示由系統自動記錄。',
    )
    action = models.CharField(
        '操作類型',
        max_length=20,
        choices=Action.choices,
        default=Action.OTHER,
    )
    card_id = models.PositiveIntegerField('卡片 ID', null=True, blank=True)
    card_title = models.CharField('卡片標題', max_length=200, blank=True)
    detail = models.TextField('詳細內容', blank=True)
    created_at = models.DateTimeField('發生時間', auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        verbose_name = '操作紀錄'
        verbose_name_plural = '操作紀錄'
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['card_id']),
        ]

    @property
    def card_display(self):
        if self.card_title and self.card_id:
            return f'{self.card_title} (#{self.card_id})'
        if self.card_title:
            return self.card_title
        if self.card_id:
            return f'#{self.card_id}'
        return '—'

    def __str__(self):
        return f'{self.get_action_display()} - {self.card_display}'
