"""專案路由：只負責用 include() 串接各 App，請勿在此撰寫 App 內部路由。"""
from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('boards/', include('boards.urls')),      # 益
    path('labels/', include('labels.urls')),      # 宇
    path('activity/', include('activity.urls')),  # 鋼鐵人
]