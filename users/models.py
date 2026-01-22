from django.db import models
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender='auth.User')
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender='auth.User')
def save_user_profile(sender, instance, **kwargs):
    try:
        instance.userprofile.save()
    except UserProfile.DoesNotExist:
        UserProfile.objects.create(user=instance)


# Create your models here.
class UserProfile(models.Model):
    ROLE_USER = 'user'
    ROLE_ADMIN = 'admin'
    ROLE_CHOICES = [
        (ROLE_USER, 'User'),
        (ROLE_ADMIN, 'Admin'),
    ]

    user = models.OneToOneField('auth.User', on_delete=models.CASCADE)
    bio = models.TextField(blank=True, max_length=500, help_text="Short bio about yourself")
    avatar_url = models.URLField(blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_USER)
    nickname = models.CharField(max_length=50, blank=True, help_text="Optional nickname/handle")
    sustainability_interests = models.JSONField(default=list, blank=True, help_text="List of sustainability interests")
    
    SUSTAINABILITY_CHOICES = [
        ('recycling', 'Recycling'),
        ('composting', 'Composting'),
        ('energy_conservation', 'Energy Conservation'),
        ('sustainable_fashion', 'Sustainable Fashion'),
        ('zero_waste', 'Zero Waste'),
        ('renewable_energy', 'Renewable Energy'),
        ('water_conservation', 'Water Conservation'),
        ('sustainable_transportation', 'Sustainable Transportation'),
        ('local_food', 'Local & Organic Food'),
        ('upcycling', 'Upcycling & Repurposing'),
        ('minimalism', 'Minimalism'),
        ('green_building', 'Green Building & Design'),
    ]

    def __str__(self):
        return self.user.username
    
    def get_sustainability_display(self):
        if not self.sustainability_interests:
            return []
        choices_dict = dict(self.SUSTAINABILITY_CHOICES)
        return [choices_dict.get(key, key) for key in self.sustainability_interests if key in choices_dict]
    