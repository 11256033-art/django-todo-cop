from django.urls import path

from . import views

app_name = 'boards'

urlpatterns = [
    path('', views.index, name='index'),
    path('new/', views.board_create, name='create'),
    path('<int:pk>/', views.board_detail, name='detail'),
    path('<int:pk>/edit/', views.board_update, name='update'),
    path('<int:pk>/delete/', views.board_delete, name='delete'),
    path('<int:board_pk>/cards/new/', views.card_create, name='card_create'),
    path('cards/<int:pk>/edit/', views.card_update, name='card_update'),
    path('cards/<int:pk>/delete/', views.card_delete, name='card_delete'),
    path('cards/<int:pk>/move/', views.card_move, name='card_move'),
]