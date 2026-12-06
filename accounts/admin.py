from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.utils.html import format_html
from .models import Profile


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = '个人资料与头像'


class UserAdmin(BaseUserAdmin):
    inlines = (ProfileInline,)
    list_display = ('user_with_avatar', 'email', 'nickname_col', 'post_count_col', 'is_staff', 'is_active', 'date_joined')
    list_select_related = ('profile',)
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('个人基本信息', {'fields': (('first_name', 'last_name'), 'email')}),
        (
            '账户角色与状态',
            {
                'fields': (('is_active', 'is_staff', 'is_superuser'), 'groups', 'user_permissions'),
            },
        ),
        ('登录与注册时间', {'fields': ('last_login', 'date_joined'), 'classes': ('adm-inspector',)}),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related('profile')
            .annotate(pub_posts=Count('blog_posts', filter=Q(blog_posts__status='published')))
        )

    @admin.display(description='登录账号', ordering='username')
    def user_with_avatar(self, obj):
        profile = getattr(obj, 'profile', None)
        if profile and profile.image:
            return format_html(
                '<span class="adm-user-chip"><img src="{}" alt=""><strong>{}</strong></span>',
                profile.image.url,
                obj.username,
            )
        return obj.username

    @admin.display(description='显示昵称', ordering='profile__nickname')
    def nickname_col(self, obj):
        profile = getattr(obj, 'profile', None)
        return (profile.nickname if profile and profile.nickname else '—')

    @admin.display(description='已发布文章', ordering='pub_posts')
    def post_count_col(self, obj):
        return obj.pub_posts


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('avatar_col', 'user', 'nickname', 'location', 'birth_date')
    list_display_links = ('avatar_col', 'user')
    search_fields = ('user__username', 'nickname', 'location', 'bio')
    list_select_related = ('user',)

    @admin.display(description='头像')
    def avatar_col(self, obj):
        if obj.image:
            return format_html('<img src="{}" alt="" class="adm-avatar-sm">', obj.image.url)
        return '—'
