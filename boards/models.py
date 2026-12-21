from django.db import models
from django.urls import reverse


class Board(models.Model):
    name = models.CharField('看板名稱', max_length=100)
    description = models.TextField('說明', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('boards:detail', args=[self.pk])


class Card(models.Model):
    class Status(models.TextChoices):
        TODO = 'todo', '待辦'
        DOING = 'doing', '進行中'
        DONE = 'done', '已完成'

    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name='cards')
    title = models.CharField('標題', max_length=200)
    description = models.TextField('描述', blank=True)
    status = models.CharField('狀態', max_length=10, choices=Status.choices, default=Status.TODO)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return self.title