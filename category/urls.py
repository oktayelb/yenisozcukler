from django.urls import path

from .views import category

urlpatterns = [
    path('api/categories', category.get, name='get_categories'),
]
