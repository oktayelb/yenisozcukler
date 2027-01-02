from django.urls import path
from . import views

urlpatterns = [
    path('api/login', views.login, name='login'),
    path('api/register', views.register, name='register'),
    path('api/logout', views.logout, name='logout'),
    path('api/legal-texts/accept', views.accept_legal_texts, name='accept_legal_texts'),
    path('api/profile', views.get_profile, name='get_user_profile'),
    path('api/password', views.change_password, name='change_password'),
    path('api/username', views.change_username, name='change_username'),
]
