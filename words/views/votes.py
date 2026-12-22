from rest_framework.decorators import api_view
from rest_framework.response import Response

from django.shortcuts import get_object_or_404
from django_ratelimit.decorators import ratelimit
from django.core.cache import cache
from django.db.models import F
from django.db import transaction, IntegrityError

from core.http import get_client_ip, universal_rate_key
from logs.logger import log_activity
from notifications.models import Notification
from words.models import Comment, CommentVote, Word, WordVote


@ratelimit(key='ip', rate='100/m', method='POST', block=False)
@ratelimit(key=universal_rate_key, rate='15/m', method='POST', block=False)
@api_view(['POST'])
@transaction.atomic 
def vote(request, entity_type, entity_id):
    if getattr(request, 'limited', False):
        return Response({'success': False, 'error': 'Çok fazla istek gönderdiniz.'}, status=429)

    client_ip = get_client_ip(request)
    user = request.user
    
    action = request.data.get('action') 
    if action not in ['like', 'dislike']:
        return Response({'error': 'Geçersiz işlem.'}, status=400)

    vote_val = 1 if action == 'like' else -1

    if entity_type == 'word':
        ModelClass = Word
        VoteClass = WordVote
        lookup_field = 'word'
    elif entity_type == 'comment':
        ModelClass = Comment
        VoteClass = CommentVote
        lookup_field = 'comment'
    else:
        return Response({'error': 'Geçersiz tip.'}, status=404)

    obj = get_object_or_404(ModelClass.objects.select_for_update(), id=entity_id)
    
    if entity_type == 'word' and obj.status != 'approved':
        return Response({'error': 'Geçersiz içerik.'}, status=404)

    existing_vote = VoteClass.objects.filter(user=user, **{lookup_field: obj}).first()
    response_action = 'none'

    if existing_vote:
        if existing_vote.value == vote_val:
            existing_vote.delete()
            obj.score = F('score') - vote_val
            response_action = 'none'
        else:
            existing_vote.value = vote_val
            existing_vote.save(update_fields=['value'])
            obj.score = F('score') + (vote_val * 2)
            response_action = 'liked' if vote_val == 1 else 'disliked'
    else:
        try:
            new_vote = VoteClass(
                value=vote_val,
                ip_address=client_ip,
                user=user,
                **{lookup_field: obj}
            )
            new_vote.save()
        except IntegrityError:
            return Response({'error': 'Oy zaten kaydedildi.'}, status=409)
        obj.score = F('score') + vote_val
        response_action = 'liked' if vote_val == 1 else 'disliked'

    obj.save(update_fields=['score'])
    obj.refresh_from_db()

    owner = obj.user if hasattr(obj, 'user') else None
    if owner and owner != user:
        prefix = 'word' if entity_type == 'word' else 'comment'
        like_type = f'{prefix}_like'
        dislike_type = f'{prefix}_dislike'
        current_type = like_type if vote_val == 1 else dislike_type
        opposite_type = dislike_type if vote_val == 1 else like_type

        lookup_kwargs = {'word': obj} if entity_type == 'word' else {'comment': obj}

        if response_action == 'none':
            updated = Notification.objects.filter(
                recipient=owner, actor=user, notification_type=current_type, **lookup_kwargs
            ).update(is_active=False)
            
            if updated:
                cache.delete(f'notif_unread_{owner.id}')
        else:
            Notification.objects.filter(
                recipient=owner, actor=user, notification_type=opposite_type, **lookup_kwargs
            ).update(is_active=False)
            
            defaults = {'comment': None} if entity_type == 'word' else {'word': obj.word}
            defaults['is_active'] = True
            
            notif, created = Notification.objects.get_or_create(
                recipient=owner, actor=user, notification_type=current_type, 
                **lookup_kwargs, defaults=defaults
            )
            
            if not created and not notif.is_active:
                notif.is_active = True
                notif.is_read = False
                notif.save(update_fields=['is_active', 'is_read'])
                cache.delete(f'notif_unread_{owner.id}')
            elif created:
                cache.delete(f'notif_unread_{owner.id}')

    log_activity(
        request,
        detail=f'{entity_type} #{entity_id} {action} -> {response_action}'
    )
    return Response({
        'success': True,
        'new_score': obj.score,
        'user_action': response_action
    })
