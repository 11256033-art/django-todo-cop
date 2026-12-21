from django.urls import path

from . import views

app_name = 'activity'

urlpatterns = [
    path('', views.index, name='index'),
    path('assignments/', views.assignment_list, name='assignment_list'),
    path('assignments/new/', views.assignment_create, name='assignment_create'),
    path(
        'assignments/<int:pk>/unassign/',
        views.assignment_unassign,
        name='assignment_unassign',
    ),
    path('logs/', views.log_list, name='log_list'),
    path('logs/new/', views.log_create, name='log_create'),
]
