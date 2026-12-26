from django.urls import path

from . import views

urlpatterns = [
    path('api/telegram-update', views.receive, name='receive_telegram_update'),
]
