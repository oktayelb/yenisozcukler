from django.urls import path

from .views import vote

urlpatterns = [
    path('api/vote/<str:entity_type>/<int:entity_id>', vote.vote, name='vote'),
]
