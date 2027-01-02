import logging

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from django.shortcuts import get_object_or_404
from django_ratelimit.decorators import ratelimit
from django.contrib import auth
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count, Sum
from django.db import transaction, IntegrityError

from comments.models import Comment
from words.models import Word
from core.text import turkish_lower
from core.http import universal_rate_key, login_username_key
from core.turnstile import passed_turnstile
from logs.logger import log_activity
from .legal_texts import record_acceptance
from .serializers import AuthSerializer, ChangeUsernameSerializer

logger = logging.getLogger(__name__)

@ratelimit(key='ip', rate='20/m', method='POST')
@ratelimit(key=login_username_key, rate='5/10m', method='POST')
@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    if not passed_turnstile(request):
        log_activity(request, 'login_failed', detail='CAPTCHA doğrulanamadı')
        return Response({'success': False, 'error': 'Lütfen robot olmadığınızı doğrulayın.'}, status=400)

    username = turkish_lower(request.data.get('username', '').strip())
    password = request.data.get('password', '')

    if not username or not password:
        log_activity(request, 'login_failed', detail='Eksik veri', username=username)
        return Response({'success': False, 'error': 'Geçersiz veri.'}, status=400)

    try:
        db_user = User.objects.get(username__iexact=username)
        canonical_username = db_user.username
    except User.DoesNotExist:
        canonical_username = username
    except User.MultipleObjectsReturned:
        canonical_username = username

    user = auth.authenticate(request, username=canonical_username, password=password)

    if user is None:
        log_activity(request, 'login_failed', detail='Hatalı kullanıcı adı veya şifre', username=canonical_username)
        return Response({'success': False, 'error': 'Bu kullanıcı adı veya şifre hatalı.'}, status=400)
    
    auth.login(request, user)    

    return Response({'success': True, 'username': user.username, 'message': 'Giriş başarılı.'})

@ratelimit(key=universal_rate_key, rate='2/h', method='POST')
@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    if not passed_turnstile(request):
        log_activity(request, 'register_failed', detail='CAPTCHA doğrulanamadı')
        return Response({'success': False, 'error': 'Lütfen robot olmadığınızı doğrulayın.'}, status=400)

    serializer = AuthSerializer(data=request.data)
    if serializer.is_valid():
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']

        if User.objects.filter(username=username).exists():
            log_activity(request, 'register_failed', detail='Kullanıcı adı alınmış', username=username)
            return Response({'success': False, 'error': 'Bu kullanıcı adı zaten alınmış.'}, status=400)

        try:
            validate_password(password)
        except DjangoValidationError as e:
            log_activity(request, 'register_failed', detail=e.messages[0], username=username)
            return Response({'success': False, 'error': e.messages[0]}, status=400)

        try:
            with transaction.atomic():
                user = User.objects.create_user(username=username, password=password)
                record_acceptance(user)
                auth.login(request, user)
                return Response({'success': True, 'username': user.username, 'message': 'Kayıt başarılı.'}, status=201)
        except IntegrityError:
            log_activity(request, 'register_failed', detail='Kullanıcı adı alınmış', username=username)
            return Response({'success': False, 'error': 'Bu kullanıcı adı zaten alınmış.'}, status=400)
        except Exception as e:
            logger.error('register failed for username=%s: %s', username, e, exc_info=True)
            log_activity(request, 'register_failed', detail='Sunucu hatası', username=username)
            return Response({'success': False, 'error': 'Kayıt oluşturulamadı.'}, status=500)

    first_error = next(iter(serializer.errors.values()))[0] if serializer.errors else "Geçersiz veri."
    log_activity(request, 'register_failed', detail=first_error)
    return Response({'success': False, 'error': first_error}, status=400)

@ratelimit(key='ip', rate='10/m', method='POST')
@api_view(['POST'])
@permission_classes([AllowAny])
def logout(request):
    log_activity(request, user=request.user)
    auth.logout(request)
    return Response({'success': True})

@ratelimit(key=universal_rate_key, rate='20/h', method='POST')
@api_view(['POST'])
def accept_legal_texts(request):
    record_acceptance(request.user)
    return Response({'success': True})

@ratelimit(key='ip', rate='300/m', method='GET')
@api_view(['GET'])
@permission_classes([AllowAny])
def get_profile(request):
    target_username = request.GET.get('username')

    if target_username:
        user = get_object_or_404(User, username__iexact=target_username)
    else:
        if request.user.is_authenticated:
            user = request.user
        else:
            return Response({'error': 'Kullanıcı bulunamadı.'}, status=404)
    
    word_stats = Word.objects.filter(user=user, status='approved').aggregate(
        total_words=Count('id'),
        total_score=Sum('score')
    )
    comment_count = Comment.objects.filter(user=user).count()
    
    return Response({
        'username': user.username,
        'date_joined': user.date_joined.strftime('%d.%m.%Y'),
        'word_count': word_stats['total_words'] or 0,
        'comment_count': comment_count,
        'total_score': word_stats['total_score'] or 0
    })

@ratelimit(key=universal_rate_key, rate='3/h', method='PATCH')
@api_view(['PATCH'])
def change_password(request):
    user = request.user
    current_password = request.data.get('current_password')
    new_password = request.data.get('new_password')

    if not current_password:
        return Response({'success': False, 'error': 'Mevcut şifrenizi girmeniz gerekiyor.'}, status=400)
    if len(current_password) > 60:
        return Response({'success': False, 'error': 'Mevcut şifre hatalı.'}, status=400)

    if not auth.authenticate(request, username=user.username, password=current_password):
        log_activity(request, detail='Mevcut şifre hatalı')
        return Response({'success': False, 'error': 'Mevcut şifre hatalı.'}, status=400)

    if not new_password or len(new_password) < 6:
        return Response({'success': False, 'error': 'Yeni şifre en az 6 karakter olmalı.'}, status=400)
    if len(new_password) > 60:
        return Response({'success': False, 'error': 'Yeni şifre en fazla 60  karakter olabilir.'}, status=400)

    try:
        validate_password(new_password, user=user)
    except DjangoValidationError as e:
        return Response({'success': False, 'error': e.messages[0]}, status=400)

    user.set_password(new_password)
    user.save()
    auth.update_session_auth_hash(request, user)
    
    log_activity(request, detail='Şifre güncellendi')
    return Response({'success': True, 'message': 'Şifreniz başarıyla güncellendi.'})

@ratelimit(key=universal_rate_key, rate='2/d', method='PATCH')
@api_view(['PATCH'])
def change_username(request):
    serializer = ChangeUsernameSerializer(data=request.data, context={'request': request})
    
    if serializer.is_valid():
        new_username = serializer.validated_data['new_username']
        user = request.user
        old_username = user.username

        try:
            with transaction.atomic():
                user.username = new_username
                user.save()
                
                log_activity(request, detail=f'{old_username} -> {new_username}')
                return Response({'success': True, 'message': 'Kullanıcı adı başarıyla değiştirildi.'})
                
        except Exception:
            return Response({'success': False, 'error': 'Veritabanı güncelleme hatası.'}, status=500)
    
    first_error = next(iter(serializer.errors.values()))[0]
    return Response({'success': False, 'error': first_error}, status=400)
    
