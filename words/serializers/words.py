from rest_framework import serializers

from core.text import (
    turkish_lower, turkish_to_ascii, clean_text, clean_word, validate_example_text,
)
from words.models import Category, Word


def generate_unique_slug(word_text):
    base = turkish_to_ascii(word_text)
    existing = set(Word.objects.filter(slug__startswith=base).values_list('slug', flat=True))
    slug = base
    counter = 2
    while slug in existing:
        slug = f'{base}{counter}'
        counter += 1
    return slug


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description']


class WordSerializer(serializers.ModelSerializer):
    score = serializers.IntegerField(read_only=True)
    user_vote = serializers.SerializerMethodField()
    comment_count = serializers.IntegerField(read_only=True)
    categories = CategorySerializer(many=True, read_only=True)
    author = serializers.CharField(source='user.username', allow_null=True, read_only=True)

    class Meta:
        model = Word
        fields = ['id', 'word', 'slug', 'author', 'score', 'timestamp', 'user_vote', 'definition', 'example', 'etymology', 'comment_count', 'categories']

    def get_user_vote(self, obj):
        votes = self.context.get('user_votes', {})
        vote_value = votes.get(obj.id)
        
        if vote_value == 1: return 'like'
        if vote_value == -1: return 'dislike'
        return None

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['def'] = data.pop('definition', None) 
        return data


class WordCreateSerializer(serializers.ModelSerializer):
    category_ids = serializers.PrimaryKeyRelatedField(
        many=True, 
        queryset=Category.objects.filter(is_active=True), 
        required=False, 
        write_only=True
    )
    
    class Meta:
        model = Word
        fields = ['word', 'definition', 'example', 'etymology', 'category_ids']

    def create(self, validated_data):
        categories = validated_data.pop('category_ids', [])
        slug = generate_unique_slug(validated_data['word'])
        word = Word.objects.create(slug=slug, **validated_data)
        
        if categories:
            word.categories.set(categories)
            
        return word

    def validate_word(self, value):
        return turkish_lower(clean_word(value, "Sözcük", 50))

    def validate_definition(self, value):
        return turkish_lower(clean_text(value, "Tanım", 300))

    def validate_example(self, value):
        return validate_example_text(value)
        
    def validate_etymology(self, value):
        return clean_text(value, "Köken bilgisi", 200)
