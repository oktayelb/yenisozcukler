from django.urls import path
from .views import words

urlpatterns = [
    path('api/words', words.get, name='get_words'),
    path('api/word-by-slug/<slug:word_slug>', words.get, name='get_word_by_slug'),
    path('api/word-index', words.get_index, name='get_word_index'),
    path('api/word', words.add, name='add_word'),
    path('api/word/turnstile-check', words.check_turnstile, name='check_word_turnstile'),
]
