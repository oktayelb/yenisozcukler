from django_ratelimit.decorators import ratelimit
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from category.models import Category
from category.serializers import CategorySerializer


@ratelimit(key='ip', rate='600/m', method='GET')
@api_view(['GET'])
@permission_classes([AllowAny])
def get(request):
    categories = Category.objects.filter(is_active=True)
    serializer = CategorySerializer(categories, many=True)
    return Response({'success': True, 'categories': serializer.data})
