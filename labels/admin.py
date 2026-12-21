from django.contrib import admin

from .models import Label


@admin.register(Label)
class LabelAdmin(admin.ModelAdmin):
    list_display = ("name", "color", "is_active", "updated_at")
    list_filter = ("is_active", "color")
    search_fields = ("name", "description")
