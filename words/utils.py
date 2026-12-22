import random
import time

from django.core.cache import cache
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import Count, Q
from rest_framework.response import Response

from core.text import turkish_index_letter, turkish_sort_key
from .models import WORD_INDEX_CACHE_KEY, Word, WordVote
from .serializers import WordSerializer

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 50
MAX_SEARCH_LENGTH = 40

DEFAULT_SORT = 'date_desc'
SORT_ORDERS = {
    'date_desc': ['-timestamp'],
    'date_asc': ['timestamp'],
    'score_desc': ['-score', '-timestamp'],
    'score_asc': ['score', '-timestamp'],
}

FEED_CACHE_SECONDS = 45
FEED_CACHE_MAX_PAGE = 10
WORD_INDEX_CACHE_SECONDS = 10 * 60

WORD_TURNSTILE_SESSION_KEY = 'word_turnstile_passed_at'
WORD_TURNSTILE_PASS_SECONDS = 10 * 60


def approved_words():
    return (
        Word.objects.filter(status='approved')
        .annotate(comment_count=Count('comments'))
        .select_related('user')
        .prefetch_related('categories')
    )


def filter_words(words, params):
    username = params.get('username')
    if username:
        words = words.filter(user__username__iexact=username)

    category_slug = params.get('tag')
    if category_slug:
        words = words.filter(categories__slug=category_slug)

    search_query = params.get('search', '').strip()[:MAX_SEARCH_LENGTH]
    if search_query:
        words = words.filter(
            Q(word__icontains=search_query) |
            Q(definition__icontains=search_query)
        )

    return words


def sort_words(words, params):
    sort = params.get('sort')
    if sort not in SORT_ORDERS:
        sort = DEFAULT_SORT
    return words.order_by(*SORT_ORDERS[sort])


def get_page_size(params):
    try:
        page_size = int(params.get('limit', DEFAULT_PAGE_SIZE))
    except ValueError:
        return DEFAULT_PAGE_SIZE
    if page_size < 1:
        return DEFAULT_PAGE_SIZE
    return min(page_size, MAX_PAGE_SIZE)


def paginate(queryset, params):
    paginator = Paginator(queryset, get_page_size(params))
    try:
        page = paginator.page(params.get('page', 1))
    except (PageNotAnInteger, EmptyPage):
        return [], paginator.count
    return list(page), paginator.count


def get_user_votes(user, words):
    if not user.is_authenticated:
        return {}

    word_ids = [word.id for word in words]
    votes = WordVote.objects.filter(user=user, word_id__in=word_ids)
    return dict(votes.values_list('word_id', 'value'))


def serialize_words(request, words):
    context = {'user_votes': get_user_votes(request.user, words)}
    return WordSerializer(words, many=True, context=context).data


def word_response(request, word):
    return Response({'success': True, 'word': serialize_words(request, [word])[0]})


def get_feed_cache_key(request):
    params = request.GET
    if request.user.is_authenticated:
        return None
    if params.get('username') or params.get('tag') or params.get('search'):
        return None
    if get_page_size(params) != DEFAULT_PAGE_SIZE:
        return None

    sort = params.get('sort', DEFAULT_SORT)
    if sort not in SORT_ORDERS:
        return None

    try:
        page_number = int(params.get('page', 1))
    except ValueError:
        return None
    if page_number < 1 or page_number > FEED_CACHE_MAX_PAGE:
        return None

    return f'words_feed:{page_number}:{sort}'


def build_word_index():
    rows = Word.objects.filter(status='approved', slug__isnull=False).values('slug', 'word', 'definition')

    entries = []
    for row in rows:
        entries.append({
            'slug': row['slug'],
            'word': row['word'],
            'definition': row['definition'],
            'letter': turkish_index_letter(row['word']),
        })

    def sort_key_of_entry(entry):
        return turkish_sort_key(entry['word'])

    entries.sort(key=sort_key_of_entry)
    return entries


def get_word_index_entries():
    entries = cache.get(WORD_INDEX_CACHE_KEY)
    if entries is None:
        entries = build_word_index()
        cache.set(WORD_INDEX_CACHE_KEY, entries, WORD_INDEX_CACHE_SECONDS)
    return entries


def pick_random_word(excluded_slug):
    slugs = [entry['slug'] for entry in get_word_index_entries()]
    if not slugs:
        return None

    other_slugs = [slug for slug in slugs if slug != excluded_slug]
    chosen_slug = random.choice(other_slugs or slugs)
    return approved_words().filter(slug=chosen_slug).first()


def use_word_turnstile_pass(request):
    passed_at = request.session.pop(WORD_TURNSTILE_SESSION_KEY, None)
    if passed_at is None:
        return False
    return time.time() - passed_at < WORD_TURNSTILE_PASS_SECONDS
