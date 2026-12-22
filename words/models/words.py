from django.db import models
from django.contrib.auth.models import User


REJECTION_REASONS = [
    ("Bu sözcük zaten Türkçede mevcut.", "Bu sözcük zaten Türkçede mevcut."),
    ("Tanım yeterince açık değil.", "Tanım yeterince açık değil."),
    ("Uygunsuz veya hakaret içerikli içerik.", "Uygunsuz veya hakaret içerikli içerik."),
    ("Sözcük daha önce önerilmiş.", "Sözcük daha önce önerilmiş."),
    ("Kök yapısı Türkçe dil kurallarına uygun değil.", "Kök yapısı Türkçe dil kurallarına uygun değil."),
]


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

    def __str__(self):
        return self.word
