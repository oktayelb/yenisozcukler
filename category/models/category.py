from django.db import models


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
