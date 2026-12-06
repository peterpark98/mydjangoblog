from django.contrib import admin
from django.utils.html import format_html
from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('actor', 'verb', 'recipient', 'read_badge', 'timestamp')
    list_filter = ('read', 'timestamp')
    search_fields = ('recipient__username', 'actor__username', 'verb')
    list_select_related = ('recipient', 'actor', 'content_type')
    list_per_page = 20
    actions = ('mark_as_read', 'mark_as_unread')

    @admin.display(description='状态', ordering='read')
    def read_badge(self, obj):
        if obj.read:
            return format_html('<span class="adm-badge adm-badge-outline">已读</span>')
        return format_html('<span class="adm-badge adm-badge-brand">未读</span>')

    @admin.action(description='将所选通知标记为「已读」')
    def mark_as_read(self, request, queryset):
        updated = queryset.update(read=True)
        self.message_user(request, f'已将 {updated} 条通知标记为已读。')

    @admin.action(description='将所选通知标记为「未读」')
    def mark_as_unread(self, request, queryset):
        updated = queryset.update(read=False)
        self.message_user(request, f'已将 {updated} 条通知标记为未读。')
