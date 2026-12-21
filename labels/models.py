from django.db import models


class Label(models.Model):
    name = models.CharField("標籤名稱", max_length=50, unique=True)
    description = models.TextField("說明", blank=True)
    color = models.CharField("顏色", max_length=7, default="#3B82F6")
    is_active = models.BooleanField("啟用", default=True)
    created_at = models.DateTimeField("建立時間", auto_now_add=True)
    updated_at = models.DateTimeField("更新時間", auto_now=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "標籤"
        verbose_name_plural = "標籤"

    def __str__(self):
        return self.name