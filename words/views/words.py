import time

from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from django.shortcuts import get_object_or_404
from django_ratelimit.decorators import ratelimit
from django.db import transaction

from core.http import verify_turnstile, get_client_ip, universal_rate_key
from logs.logger import log_activity
from words.models import Category, Word, WordVote
from words.serializers import CategorySerializer, WordAddExampleSerializer, WordCreateSerializer
from words.utils import (
    WORD_TURNSTILE_SESSION_KEY, approved_words, build_word_index, filter_words,
    paginate, pick_random_word, serialize_words, sort_words,
    use_word_turnstile_pass, word_response,
)


@ratelimit(key='ip', rate='600/m', method='GET', block=False)
@api_view(['GET'])
@permission_classes([])
def get_categories(request):
    if getattr(request, 'limited', False):
        return Response({'error': 'Too many requests'}, status=429)

    categories = Category.objects.filter(is_active=True)
    serializer = CategorySerializer(categories, many=True)
    return Response({'success': True, 'categories': serializer.data})


@ratelimit(key='ip', rate='1000/m', method='GET', block=False)
@api_view(['GET'])
@permission_classes([])
def get_words(request):
    if getattr(request, 'limited', False):
        return Response({'error': 'Too many requests'}, status=429)

    words = filter_words(approved_words(), request.GET)
    words = sort_words(words, request.GET)
    page_words, total_count = paginate(words, request.GET)

    return Response({
        'status': 'full',
        'words': serialize_words(request, page_words),
        'total_count': total_count,
    })


@ratelimit(key='ip', rate='1000/m', method='GET', block=False)
@api_view(['GET'])
@permission_classes([])
def get_word_by_slug(request, word_slug):
    if getattr(request, 'limited', False):
        return Response({'error': 'Too many requests'}, status=429)

    word = get_object_or_404(approved_words(), slug=word_slug)
    return word_response(request, word)


@ratelimit(key='ip', rate='600/m', method='GET', block=False)
@api_view(['GET'])
@permission_classes([])
def get_word_index(request):
    if getattr(request, 'limited', False):
        return Response({'error': 'Too many requests'}, status=429)

    return Response({'success': True, 'words': build_word_index()})


@ratelimit(key='ip', rate='120/m', method='GET', block=False)
@api_view(['GET'])
@permission_classes([])
def get_random_word(request):
    if getattr(request, 'limited', False):
        return Response({'error': 'Too many requests'}, status=429)

    word = pick_random_word(request.GET.get('exclude', ''))
    if word is None:
        return Response({'success': False, 'error': 'Sözcük bulunamadı.'}, status=404)

    return word_response(request, word)


@ratelimit(key='ip', rate='10/m', method='POST', block=False)
@api_view(['POST'])
@permission_classes([])
def check_word_turnstile(request):
    if getattr(request, 'limited', False):
        return Response({'success': False, 'error': 'Çok fazla istek gönderdiniz.'}, status=429)

    if not verify_turnstile(request.data.get('cf_turnstile_response')):
        return Response({'success': False, 'error': 'Lütfen robot olmadığınızı doğrulayın.'}, status=400)

    request.session[WORD_TURNSTILE_SESSION_KEY] = time.time()
    return Response({'success': True})


@ratelimit(key='ip', rate='30/m', method='POST', block=False)
@ratelimit(key=universal_rate_key, rate='5/m', method='POST', block=False)
@api_view(['POST'])
@permission_classes([])
@transaction.atomic
def add_word(request):
    if getattr(request, 'limited', False):
        return Response({'success': False, 'error': 'Çok fazla istek gönderdiniz.'}, status=429)
    
    if not request.user.is_authenticated and not use_word_turnstile_pass(request):
        captcha_token = request.data.get('cf_turnstile_response')
        if not verify_turnstile(captcha_token):
            return Response({'success': False, 'error': 'Lütfen robot olmadığınızı doğrulayın.'}, status=400)
    
    serializer = WordCreateSerializer(data=request.data, context={'request': request})
    
    if serializer.is_valid():
        client_ip = get_client_ip(request)
        save_kwargs = {'status': 'pending', 'ip_address': client_ip}
        
        if request.user.is_authenticated:
            save_kwargs['user'] = request.user
        
        word = serializer.save(**save_kwargs)
        
        if request.user.is_authenticated:
            WordVote.objects.create(
                word=word,
                user=request.user,
                value=1,
                ip_address=client_ip
            )
            word.score = 1
            word.save(update_fields=['score'])

        log_activity(request, detail=f'"{word.word}" (#{word.id}) onay bekliyor')
        return Response({'success': True})
    else:
        first_error = next(iter(serializer.errors.values()))[0]
        log_activity(request, detail=f'Reddedildi: {first_error}')
        return Response({'success': False, 'error': first_error}, status=400)


@ratelimit(key='ip', rate='20/m', method='PATCH', block=False)
@ratelimit(key=universal_rate_key, rate='5/m', method='PATCH', block=False)
@api_view(['PATCH'])
@transaction.atomic
def add_example(request):
    if getattr(request, 'limited', False):
        return Response({'success': False, 'error': 'Çok fazla istek gönderdiniz.'}, status=429)

    serializer = WordAddExampleSerializer(data=request.data)
    
    if serializer.is_valid():
        word_id = serializer.validated_data['word_id']
        new_example = serializer.validated_data['example']
        word = get_object_or_404(Word.objects.select_for_update(), id=word_id)

        if word.user != request.user:
            return Response({'success': False, 'error': 'Bu kelimeyi düzenleme yetkiniz yok.'}, status=403)

        if word.example and word.example.strip():
            return Response({'success': False, 'error': 'Bu kelimenin zaten bir örnek cümlesi var.'}, status=400)

        word.example = new_example
        word.save(update_fields=['example'])
        log_activity(request, detail=f'"{word.word}" (#{word.id})')
        return Response({'success': True, 'message': 'Örnek cümle başarıyla eklendi.'})

    first_error = next(iter(serializer.errors.values()))[0]
    return Response({'success': False, 'error': first_error}, status=400)
