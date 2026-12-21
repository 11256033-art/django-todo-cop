from django.contrib import admin

from .models import ActivityLog, Assignment


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = (
        'card_title',
        'card_id',
        'assignee',
        'assigned_by',
        'is_active',
        'created_at',
        'updated_at',
    )
    list_filter = ('is_active', 'created_at')
    search_fields = (
        'card_title',
        '=card_id',
        'assignee__username',
        'assigned_by__username',
    )
    readonly_fields = ('created_at', 'updated_at')
    list_select_related = ('assignee', 'assigned_by')
    list_per_page = 30
    date_hierarchy = 'created_at'


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'action', 'card_display', 'actor', 'detail')
    list_filter = ('action', 'created_at')
    search_fields = ('card_title', '=card_id', 'detail', 'actor__username')
    readonly_fields = ('created_at',)
    list_select_related = ('actor',)
    list_per_page = 30
    date_hierarchy = 'created_at'

    @admin.display(description='卡片')
    def card_display(self, obj):
        return obj.card_display
