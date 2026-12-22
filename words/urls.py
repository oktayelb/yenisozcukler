from django.urls import path
from .views import comments, votes, words

urlpatterns = [
    path('api/words', words.get_words, name='get_words'),
    path('api/word-by-slug/<slug:word_slug>', words.get_word_by_slug, name='get_word_by_slug'),
    path('api/categories', words.get_categories, name='get_categories'),
    path('api/random-word', words.get_random_word, name='get_random_word'),
    path('api/word-index', words.get_word_index, name='get_word_index'),
    path('api/word', words.add_word, name='add_word'),
    path('api/word/turnstile-check', words.check_word_turnstile, name='check_word_turnstile'),
    path('api/example', words.add_example, name='add_example'),
    path('api/comments/<int:word_id>', comments.get_comments, name='get_comments'),
    path('api/comment', comments.add_comment, name='add_comment'),
    path('api/vote/<str:entity_type>/<int:entity_id>', votes.vote, name='vote'),
]
