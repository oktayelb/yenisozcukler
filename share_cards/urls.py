from django.urls import path

from . import views

urlpatterns = [
    path('sozcuk/<slug:word_slug>/kart.jpg', views.show_post_card, name='post_card'),
    path('sozcuk/<slug:word_slug>/onizleme.jpg', views.show_preview_card, name='preview_card'),
]
