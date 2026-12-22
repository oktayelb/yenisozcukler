from django.urls import path
from . import views

urlpatterns = [
    path('api/words', views.get_words, name='get_words'),
    path('api/word-by-slug/<slug:word_slug>', views.get_word_by_slug, name='get_word_by_slug'),
    path('api/categories', views.get_categories, name='get_categories'),
    path('api/random-word', views.get_random_word, name='get_random_word'),
    path('api/word-index', views.get_word_index, name='get_word_index'),
    path('api/word', views.add_word, name='add_word'),
    path('api/word/turnstile-check', views.check_word_turnstile, name='check_word_turnstile'),
    path('api/example', views.add_example, name='add_example'),
    path('api/comments/<int:word_id>', views.get_comments, name='get_comments'),
    path('api/comment', views.add_comment, name='add_comment'),
    path('api/vote/<str:entity_type>/<int:entity_id>', views.vote, name='vote'),
]
