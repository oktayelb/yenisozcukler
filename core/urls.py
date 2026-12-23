from django.urls import path, re_path
from django.views.generic import RedirectView
from . import seo, turnstile

urlpatterns = [
    path('robots.txt', seo.get_robots, name='robots_txt'),
    path('sitemap.xml', seo.get_sitemap, name='sitemap_xml'),
    path('favicon.ico', RedirectView.as_view(url='/static/favicon.ico', permanent=True), name='favicon_ico'),
    path('api/turnstile-check', turnstile.check, name='check_turnstile'),
    path('', seo.show_index, name='index'),
    path('sozcuk/<slug:word_slug>/', seo.show_word, name='word_detail'),
    path('kategori/<slug:slug>/', seo.show_category, name='spa_category'),
    re_path(r'^(?!api/).*$', seo.show_app, name='spa_catchall'),
]