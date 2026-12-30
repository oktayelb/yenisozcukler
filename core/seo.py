from django.shortcuts import get_object_or_404, render
from django.http import HttpResponse, HttpResponseNotFound
from django.views.decorators.clickjacking import xframe_options_sameorigin

from category.models import Category
from words.models import Word

from .http import is_bot


SITE_URL = 'https://yenisozcukler.com'

HOME_META = {
    'title': 'Yeni Sözcükler - Türkçeye Yeni Sözcükler Türet',
    'description': (
        'Yeni Türkçe sözcükler türetin, paylaşın ve oylayın. '
        'Türk dilinin gelişmesine katkıda bulunun.'
    ),
    'type': 'website',
    'url': f'{SITE_URL}/',
}

_ROBOTS_TXT = (
    "User-agent: GPTBot\n"
    "Disallow: /\n"
    "\n"
    "User-agent: OAI-SearchBot\n"
    "Allow: /\n"
    "Disallow: /api/\n"
    "Disallow: /admin/\n"
    "\n"
    "User-agent: ChatGPT-User\n"
    "Allow: /\n"
    "Disallow: /api/\n"
    "Disallow: /admin/\n"
    "\n"
    "User-agent: Googlebot\n"
    "Allow: /\n"
    "Disallow: /api/\n"
    "Disallow: /admin/\n"
    "\n"
    "User-agent: Googlebot-Image\n"
    "Allow: /\n"
    "Disallow: /api/\n"
    "Disallow: /admin/\n"
    "\n"
    "User-agent: Bingbot\n"
    "Allow: /\n"
    "Disallow: /api/\n"
    "Disallow: /admin/\n"
    "\n"
    "User-agent: DuckDuckBot\n"
    "Allow: /\n"
    "Disallow: /api/\n"
    "Disallow: /admin/\n"
    "\n"
    "User-agent: Applebot\n"
    "Allow: /\n"
    "Disallow: /api/\n"
    "Disallow: /admin/\n"
    "\n"
    "User-agent: *\n"
    "Allow: /\n"
    "Disallow: /api/\n"
    "Disallow: /admin/\n"
    "\n"
    "Sitemap: https://yenisozcukler.com/sitemap.xml\n"
)

def get_robots(request):
    return HttpResponse(_ROBOTS_TXT, content_type='text/plain')

def get_sitemap(request):
    words = (
        Word.objects
        .filter(status='approved', slug__isnull=False)
        .exclude(slug='')
        .only('slug', 'timestamp')
        .order_by('-timestamp')
    )
    categories = (
        Category.objects
        .filter(is_active=True)
        .only('slug')
        .order_by('order', 'name')
    )
    latest_word = words.first()
    return render(
        request,
        'sitemap.xml',
        {
            'words': words,
            'categories': categories,
            'latest_word': latest_word,
        },
        content_type='application/xml',
    )


def get_word_meta(word_slug):
    word = Word.objects.filter(slug=word_slug, status='approved').first()
    if word is None:
        return HOME_META
    return {
        'title': f'{word.word} - Yeni Sözcükler',
        'description': word.definition,
        'type': 'article',
        'url': f'{SITE_URL}/sozcuk/{word.slug}/',
    }


def get_category_meta(category_slug):
    category = Category.objects.filter(slug=category_slug).first()
    if category is None:
        return HOME_META
    return {
        'title': f'{category.name} Sözcükleri - Yeni Sözcükler',
        'description': category.description or f'{category.name} kategorisindeki yeni Türkçe sözcükler.',
        'type': 'website',
        'url': f'{SITE_URL}/kategori/{category.slug}/',
    }


def render_app(request, page_meta):
    return render(request, 'index.html', {'page_meta': page_meta})


@xframe_options_sameorigin
def show_index(request):
    if is_bot(request.META.get('HTTP_USER_AGENT')):
        words = Word.objects.filter(status='approved').select_related('user').order_by('-timestamp')[:50]
        response = render(request, 'bot_index.html', {'words': words})
    else:
        response = render_app(request, HOME_META)
    
    response['Vary'] = 'User-Agent'
    return response

def show_category(request, slug):
    if is_bot(request.META.get('HTTP_USER_AGENT')):
        category = get_object_or_404(Category, slug=slug)
        words = Word.objects.filter(status='approved', categories=category).select_related('user').order_by('-timestamp')[:50]
        response = render(request, 'bot_category.html', {'category': category, 'words': words})
    else:
        response = render_app(request, get_category_meta(slug))
        
    response['Vary'] = 'User-Agent'
    return response

def show_word(request, word_slug):
    if is_bot(request.META.get('HTTP_USER_AGENT')):
        word = get_object_or_404(
            Word.objects.select_related('user').prefetch_related('categories'),
            slug=word_slug,
            status='approved'
        )
        response = render(request, 'word_detail.html', {'word': word})
    else:
        response = render_app(request, get_word_meta(word_slug))

    response['Vary'] = 'User-Agent'
    return response

def show_app(request, *args, **kwargs):
    if is_bot(request.META.get('HTTP_USER_AGENT')):
        return HttpResponseNotFound()
    return render_app(request, HOME_META)
