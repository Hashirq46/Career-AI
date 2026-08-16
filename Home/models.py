from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=150, blank=True, default='')
    email = models.EmailField(blank=True, default='')
    hidden_password = models.CharField(max_length=255, default='•••••••• (Hashed & Secured)')
    date_registered = models.DateTimeField(auto_now_add=True)
    bio = models.TextField(blank=True, default='')

    def __str__(self):
        return f"{self.user.username} ({self.email or 'No email'})"

    class Meta:
        verbose_name = "Registered User Profile"
        verbose_name_plural = "Registered User Profiles"


class ResumeAnalysis(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='resumes', null=True, blank=True)
    file_name = models.CharField(max_length=255)
    resume_file = models.FileField(upload_to='resumes/', null=True, blank=True)
    extracted_text = models.TextField(blank=True, default='')
    score = models.IntegerField(default=0)
    ai_feedback = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        username = self.user.username if self.user else "Guest"
        return f"{username} - {self.file_name} ({self.score}%)"

    class Meta:
        verbose_name = "Resume Analysis"
        verbose_name_plural = "Resume Analyses"


class ChatMessage(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chats', null=True, blank=True)
    user_message = models.TextField()
    ai_response = models.TextField()
    file_name = models.CharField(max_length=255, blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        username = self.user.username if self.user else "Guest"
        return f"{username}: {self.user_message[:30]}"

    class Meta:
        verbose_name = "AI Chat History"
        verbose_name_plural = "AI Chat Histories"


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(
            user=instance,
            defaults={
                'email': instance.email or f"{instance.username}@example.com",
                'full_name': instance.get_full_name() or instance.username,
                'hidden_password': "•••••••• (Hashed & Secured)"
            }
        )
    else:
        profile, _ = UserProfile.objects.get_or_create(
            user=instance,
            defaults={
                'email': instance.email or f"{instance.username}@example.com",
                'full_name': instance.get_full_name() or instance.username,
                'hidden_password': "•••••••• (Hashed & Secured)"
            }
        )
        if instance.email and profile.email != instance.email:
            profile.email = instance.email
            profile.save()
