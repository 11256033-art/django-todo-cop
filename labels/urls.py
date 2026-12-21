from django.urls import path

from . import views

app_name = 'labels'

urlpatterns = [
    path('', views.index, name='index'),
    path('create/', views.create_label, name='create'),
    path('<int:pk>/edit/', views.edit_label, name='edit'),
    path('<int:pk>/delete/', views.delete_label, name='delete'),
]