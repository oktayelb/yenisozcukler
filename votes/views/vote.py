from rest_framework.decorators import api_view
from rest_framework.response import Response

from django.shortcuts import get_object_or_404
from django_ratelimit.decorators import ratelimit
from django.db.models import F
from django.db import transaction, IntegrityError

from comments.models import Comment
from core.http import universal_rate_key
from logs.logger import log_activity
from notifications.models import Notification
from votes.models import Vote
from words.models import Word

VOTE_VALUES = {label.lower(): value for value, label in Vote.VALUE_CHOICES}


@ratelimit(key=universal_rate_key, rate='15/m', method='POST')
@api_view(['POST'])
@transaction.atomic 
def vote(request, entity_type, entity_id):
    user = request.user
    
    action = str(request.data.get('action'))
    if action not in VOTE_VALUES:
        return Response({'error': 'Geçersiz işlem.'}, status=400)

    vote_val = VOTE_VALUES[action]

    if entity_type == 'word':
        ModelClass = Word
    elif entity_type == 'comment':
        ModelClass = Comment
    else:
        return Response({'error': 'Geçersiz tip.'}, status=404)

    obj = get_object_or_404(ModelClass.objects.select_for_update(), id=entity_id)
    
    if entity_type == 'word' and obj.status != 'approved':
        return Response({'error': 'Geçersiz içerik.'}, status=404)

    target = {entity_type: obj}
    existing_vote = Vote.objects.filter(user=user, **target).first()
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
            Vote.objects.create(user=user, value=vote_val, **target)
        except IntegrityError:
            return Response({'error': 'Oy zaten kaydedildi.'}, status=409)
        obj.score = F('score') + vote_val
        response_action = 'liked' if vote_val == 1 else 'disliked'

    obj.save(update_fields=['score'])
    obj.refresh_from_db()

    owner = obj.user
    if owner and owner != user:
        Notification.objects.filter(
            recipient=owner,
            actor=user,
            notification_type__in=[f'{entity_type}_like', f'{entity_type}_dislike'],
            **target
        ).delete()

        if response_action != 'none':
            Notification.objects.create(
                recipient=owner,
                actor=user,
                notification_type=f'{entity_type}_{action}',
                word=obj if entity_type == 'word' else obj.word,
                comment=obj if entity_type == 'comment' else None,
            )

    log_activity(
        request,
        detail=f'{entity_type} #{entity_id} {action} -> {response_action}'
    )
    return Response({
        'success': True,
        'new_score': obj.score,
        'user_action': response_action
    })
