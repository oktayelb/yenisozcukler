from django.urls import path
from . import views

urlpatterns = [
    path('api/notifications', views.get, name='get_notifications'),
    path('api/notifications/unread-count', views.count_unread, name='get_unread_count'),
    path('api/notifications/mark-read', views.mark_read, name='mark_notifications_read'),
]
