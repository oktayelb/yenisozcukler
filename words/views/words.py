from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from django.shortcuts import get_object_or_404
from django_ratelimit.decorators import ratelimit
from django.db import transaction
from django.db.models import Count

from core.http import get_client_ip, universal_rate_key
from core.text import turkish_index_letter, turkish_sort_key
from core.turnstile import passed_turnstile
from logs.logger import log_activity
from telegram_bot.messages import send_word
from votes.models import Vote
from words.models import Word
from words.serializers import WordCreateSerializer
from words.utils import filter_words, paginate, serialize_words, sort_words


@ratelimit(key='ip', rate='1000/m', method='GET')
@api_view(['GET'])
@permission_classes([AllowAny])
def get(request, word_slug=None):
    words = (
        Word.objects.filter(status='approved')
        .annotate(comment_count=Count('comments'))
        .select_related('user')
        .prefetch_related('categories')
    )

    if word_slug is not None:
        word = get_object_or_404(words, slug=word_slug)
        return Response({'success': True, 'word': serialize_words(request, [word])[0]})

    words = filter_words(words, request.GET)
    words = sort_words(words, request.GET)
    page_words, total_count = paginate(words, request.GET)

    return Response({
        'status': 'full',
        'words': serialize_words(request, page_words),
        'total_count': total_count,
    })


@ratelimit(key='ip', rate='600/m', method='GET')
@api_view(['GET'])
@permission_classes([AllowAny])
def get_index(request):
    words = Word.objects.filter(status='approved', slug__isnull=False)

    entries = []
    for word in words.values('slug', 'word', 'definition'):
        entries.append({
            'slug': word['slug'],
            'word': word['word'],
            'definition': word['definition'],
            'letter': turkish_index_letter(word['word']),
        })

    entries.sort(key=lambda entry: turkish_sort_key(entry['word']))
    return Response({'success': True, 'words': entries})


@ratelimit(key=universal_rate_key, rate='5/m', method='POST')
@api_view(['POST'])
@permission_classes([AllowAny])
def add(request):
    if not request.user.is_authenticated and not passed_turnstile(request):
        return Response({'success': False, 'error': 'Lütfen robot olmadığınızı doğrulayın.'}, status=400)
    
    serializer = WordCreateSerializer(data=request.data, context={'request': request})
    
    if serializer.is_valid():
        save_kwargs = {'status': 'pending', 'ip_address': get_client_ip(request)}
        
        if request.user.is_authenticated:
            save_kwargs['user'] = request.user
        
        with transaction.atomic():
            word = serializer.save(**save_kwargs)

            if request.user.is_authenticated:
                Vote.objects.create(
                    word=word,
                    user=request.user,
                    value=1
                )
                word.score = 1
                word.save(update_fields=['score'])

        log_activity(request, detail=f'"{word.word}" (#{word.id}) onay bekliyor')
        send_word(word)
        return Response({'success': True})
    else:
        first_error = next(iter(serializer.errors.values()))[0]
        log_activity(request, detail=f'Reddedildi: {first_error}')
        return Response({'success': False, 'error': first_error}, status=400)
