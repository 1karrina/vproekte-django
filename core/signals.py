from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Profile


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    """При создании пользователя автоматически создаётся профиль (роль по умолчанию — student)."""
    if created:
        Profile.objects.create(
            user=instance,
            role='admin' if instance.is_superuser else 'student'
        )