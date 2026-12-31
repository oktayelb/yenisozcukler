from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import cache_control
from django_ratelimit.decorators import ratelimit

from words.models import Word

CACHE_SECONDS = 60 * 60


@ratelimit(key='ip', rate='120/m', method='GET')
@cache_control(public=True, max_age=CACHE_SECONDS)
def show_post_card(request, word_slug):
    from .drawing import draw_post_card
    return _jpeg_response(draw_post_card(_get_approved_word(word_slug)))


@ratelimit(key='ip', rate='120/m', method='GET')
@cache_control(public=True, max_age=CACHE_SECONDS)
def show_preview_card(request, word_slug):
    from .drawing import draw_preview_card
    return _jpeg_response(draw_preview_card(_get_approved_word(word_slug)))


def _get_approved_word(word_slug):
    return get_object_or_404(Word, slug=word_slug, status='approved')


def _jpeg_response(jpeg):
    return HttpResponse(jpeg, content_type='image/jpeg')
