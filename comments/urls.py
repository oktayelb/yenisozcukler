from django.urls import path

from .views import comment

urlpatterns = [
    path('api/comments/<int:word_id>', comment.get, name='get_comments'),
    path('api/comment', comment.add, name='add_comment'),
]
