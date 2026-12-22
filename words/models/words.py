from django.db import models
from django.contrib.auth.models import User
from django.core.cache import cache

from core.text import turkish_to_ascii

WORD_INDEX_CACHE_KEY = 'word_index'

ANONYMOUS_AUTHOR = 'Anonim'

REJECTION_REASONS = [
    ("Bu sözcük zaten Türkçede mevcut.", "Bu sözcük zaten Türkçede mevcut."),
    ("Tanım yeterince açık değil.", "Tanım yeterince açık değil."),
    ("Uygunsuz veya hakaret içerikli içerik.", "Uygunsuz veya hakaret içerikli içerik."),
    ("Sözcük daha önce önerilmiş.", "Sözcük daha önce önerilmiş."),
    ("Kök yapısı Türkçe dil kurallarına uygun değil.", "Kök yapısı Türkçe dil kurallarına uygun değil."),
]


def generate_unique_slug(word_text, exclude_id=None):
    base = turkish_to_ascii(word_text)
    qs = Word.objects.all()
    if exclude_id:
        qs = qs.exclude(id=exclude_id)
    existing = set(qs.filter(slug__startswith=base).values_list('slug', flat=True))
    slug = base
    counter = 2
    while slug in existing:
        slug = f'{base}{counter}'
        counter += 1
    return slug


class Category(models.Model):
    name = models.CharField(max_length=30)  
    slug = models.SlugField(unique=True)    
    description = models.CharField(max_length=150) 
    order = models.IntegerField(default=0)  
    is_active = models.BooleanField(default=True) 

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class Word(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='words',
        db_index=True
    )

    categories = models.ManyToManyField(
        Category,
        related_name='words',
        blank=True
    )

    word = models.CharField(max_length=50)
    slug = models.SlugField(max_length=80, unique=True, null=True, db_index=True)
    definition = models.CharField(max_length=300)
    example = models.CharField(max_length=200, default="")
    etymology = models.CharField(max_length=200, default="")

    ip_address = models.GenericIPAddressField(null=True, blank=True)

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending', db_index=True)
    rejection_reason = models.CharField(max_length=300, blank=True, default='')
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    score = models.IntegerField(default=0, db_index=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(self.word, exclude_id=self.pk)
            
        super().save(*args, **kwargs)
        
        if self.slug:
            cache.delete(f'word_slug_{self.slug}')
        cache.delete(WORD_INDEX_CACHE_KEY)

    def delete(self, *args, **kwargs):
        if self.slug:
            cache.delete(f'word_slug_{self.slug}')
        cache.delete(WORD_INDEX_CACHE_KEY)
        
        super().delete(*args, **kwargs)

    @property
    def display_author(self):
        if self.user:
            return self.user.username
        return ANONYMOUS_AUTHOR

    def __str__(self):
        return self.word
