from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from .models import UserProfile, ResumeAnalysis, ChatMessage

admin.site.site_header = "CareerAI Administration"
admin.site.site_title = "CareerAI Admin"
admin.site.index_title = "Welcome to CareerAI Dashboard"


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile Info'
    readonly_fields = ('hidden_password', 'date_registered')
    extra = 0
    max_num = 1


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user_username', 'full_name', 'email', 'masked_password', 'date_registered')
    search_fields = ('user__username', 'full_name', 'email')
    readonly_fields = ('date_registered', 'hidden_password', 'masked_password')
    ordering = ('-date_registered',)

    def user_username(self, obj):
        return obj.user.username
    user_username.short_description = "Username"

    def masked_password(self, obj):
        return mark_safe(
            '<span style="font-family: monospace; background: #0f172a; color: #38bdf8; '
            'padding: 4px 10px; border-radius: 6px; border: 1px solid #334155; font-weight: bold;">'
            '•••••••• (Hashed & Secured)</span>'
        )
    masked_password.short_description = "Password (Hidden)"


# Re-register UserAdmin to include custom user profile and hidden password indicator safely
admin.site.unregister(User)

@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'password_status', 'date_joined', 'is_staff')
    search_fields = ('username', 'email', 'first_name', 'last_name')

    def get_inline_instances(self, request, obj=None):
        # Prevent inline formset issues when adding a brand new user in Django Admin
        if obj is None:
            return []
        return super().get_inline_instances(request, obj)

    def password_status(self, obj):
        return mark_safe(
            '<span style="font-family: monospace; background: #0f172a; color: #38bdf8; '
            'padding: 3px 8px; border-radius: 6px; border: 1px solid #334155;">'
            '•••••••• (Protected Hash)</span>'
        )
    password_status.short_description = "Password"


@admin.register(ResumeAnalysis)
class ResumeAnalysisAdmin(admin.ModelAdmin):
    list_display = ('user_display', 'file_name', 'score_badge', 'created_at')
    list_filter = ('score', 'created_at')
    search_fields = ('user__username', 'file_name', 'extracted_text')
    readonly_fields = ('created_at',)

    def user_display(self, obj):
        return obj.user.username if obj.user else "Guest"
    user_display.short_description = "User"

    def score_badge(self, obj):
        color = "#22c55e" if obj.score >= 75 else ("#f59e0b" if obj.score >= 50 else "#ef4444")
        return format_html(
            '<span style="font-weight: bold; color: {}; background: #0f172a; '
            'padding: 3px 8px; border-radius: 4px;">{}%</span>',
            color, obj.score
        )
    score_badge.short_description = "Resume Score"


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('user_display', 'short_user_message', 'file_name', 'timestamp')
    list_filter = ('timestamp',)
    search_fields = ('user__username', 'user_message', 'ai_response')
    readonly_fields = ('timestamp',)

    def user_display(self, obj):
        return obj.user.username if obj.user else "Guest"
    user_display.short_description = "User"

    def short_user_message(self, obj):
        return obj.user_message[:60] + ("..." if len(obj.user_message) > 60 else "")
    short_user_message.short_description = "User Query"