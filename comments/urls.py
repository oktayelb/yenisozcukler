from django.urls import path

from .views import comment

urlpatterns = [
    path('api/comments/<int:word_id>', comment.get_comments, name='get_comments'),
    path('api/comment', comment.add_comment, name='add_comment'),
]
