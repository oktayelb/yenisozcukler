from django.contrib import admin
from django.urls import path, include
from decouple import config

urlpatterns = [
    path(config('ADMIN_PATH'), admin.site.urls),
    path('', include('accounts.urls')),
    path('', include('category.urls')),
    path('', include('words.urls')),
    path('', include('comments.urls')),
    path('', include('votes.urls')),
    path('', include('notifications.urls')),
    path('', include('telegram_bot.urls')),
    path('', include('logs.urls')),
    path('', include('share_cards.urls')),
    path('', include('core.urls')),
]


 