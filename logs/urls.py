from django.urls import path

from . import ban_pass, views

urlpatterns = [
    path(ban_pass.PATH.lstrip('/'), views.grant_pass, name='ban_pass'),
]
