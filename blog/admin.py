from django.contrib import admin
from django.db.models import Count, Q
from django.utils.html import format_html
from django.utils.text import Truncator
from .models import Post, Category, Comment


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = (
        'title_cell',
        'status_badge',
        'category_badge',
        'author_cell',
        'views',
        'comment_count_col',
        'publish_col',
        'preview_link',
    )
    list_display_links = ('title_cell',)
    list_filter = ('status', 'category', 'publish', 'author')
    search_fields = ('title', 'content', 'author__username', 'author__profile__nickname')
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'publish'
    ordering = ('-publish',)
    list_per_page = 15
    readonly_fields = ('views', 'created', 'updated')
    actions = ('make_published', 'make_draft')

    fieldsets = (
        (
            '文章核心内容',
            {
                'fields': ('title', 'content'),
            },
        ),
        (
            '发布控制与数据统计',
            {
                'fields': ('status', 'author', 'publish', ('views', 'created', 'updated')),
                'classes': ('adm-inspector',),
            },
        ),
        (
            '专栏分类与封面',
            {
                'fields': ('category', 'image', 'slug'),
                'classes': ('adm-inspector',),
            },
        ),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related('author__profile', 'category')
            .annotate(active_comments=Count('comments', filter=Q(comments__active=True)))
        )

    @admin.display(description='文章标题', ordering='title')
    def title_cell(self, obj):
        if obj.image:
            return format_html(
                '<span class="adm-post-cell">'
                '<img src="{}" alt="" class="adm-post-thumb">'
                '<span class="adm-post-title">{}</span>'
                '</span>',
                obj.image.url,
                obj.title,
            )
        return format_html(
            '<span class="adm-post-cell">'
            '<span class="adm-post-thumb-placeholder">'
            '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14 2 14 8 20 8"/></svg>'
            '</span>'
            '<span class="adm-post-title">{}</span>'
            '</span>',
            obj.title,
        )

    @admin.display(description='状态', ordering='status')
    def status_badge(self, obj):
        if obj.status == 'published':
            return format_html('<span class="adm-badge adm-badge-dot adm-badge-success">已发布</span>')
        return format_html('<span class="adm-badge adm-badge-dot adm-badge-warning">草稿</span>')

    @admin.display(description='分类', ordering='category__name')
    def category_badge(self, obj):
        if obj.category:
            return format_html('<span class="adm-badge adm-badge-secondary">{}</span>', obj.category.name)
        return format_html('<span class="adm-badge adm-badge-outline">未分类</span>')

    @admin.display(description='作者', ordering='author__username')
    def author_cell(self, obj):
        profile = getattr(obj.author, 'profile', None)
        name = (profile.nickname if profile and profile.nickname else obj.author.username)
        avatar_url = profile.image.url if profile and profile.image else ''
        if avatar_url:
            return format_html(
                '<span class="adm-user-chip"><img src="{}" alt="">{}</span>',
                avatar_url,
                name,
            )
        return name

    @admin.display(description='评论', ordering='active_comments')
    def comment_count_col(self, obj):
        return obj.active_comments

    @admin.display(description='发布时间', ordering='publish')
    def publish_col(self, obj):
        from django.utils import timezone
        return timezone.localtime(obj.publish).strftime('%Y-%m-%d %H:%M')

    @admin.display(description='预览')
    def preview_link(self, obj):
        if obj.status == 'published':
            return format_html(
                '<a href="{}" target="_blank" rel="noopener" class="adm-ext-link">'
                '查看 <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" x2="21" y1="14" y2="3"/></svg></a>',
                obj.get_absolute_url(),
            )
        return format_html('<span class="adm-muted-dash">—</span>')

    @admin.action(description='将所选文章批量设为「已发布」')
    def make_published(self, request, queryset):
        updated = queryset.update(status='published')
        self.message_user(request, f'已成功发布 {updated} 篇文章。')

    @admin.action(description='将所选文章批量转为「草稿」')
    def make_draft(self, request, queryset):
        updated = queryset.update(status='draft')
        self.message_user(request, f'已将 {updated} 篇文章转为草稿。')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'published_count_col', 'draft_count_col', 'visit_link')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(
                pub_count=Count('posts', filter=Q(posts__status='published')),
                dft_count=Count('posts', filter=Q(posts__status='draft')),
            )
        )

    @admin.display(description='已发布文章', ordering='pub_count')
    def published_count_col(self, obj):
        return obj.pub_count

    @admin.display(description='草稿数', ordering='dft_count')
    def draft_count_col(self, obj):
        return obj.dft_count

    @admin.display(description='前台页面')
    def visit_link(self, obj):
        return format_html(
            '<a href="{}" target="_blank" rel="noopener" class="adm-ext-link">'
            '浏览专栏 <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" x2="21" y1="14" y2="3"/></svg></a>',
            obj.get_absolute_url(),
        )


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('author_col', 'short_content', 'type_badge', 'post', 'active_badge', 'created_on')
    list_display_links = ('short_content',)
    list_filter = ('active', 'created_on')
    search_fields = ('user__username', 'user__profile__nickname', 'post__title', 'content')
    list_per_page = 20
    readonly_fields = ('created_on',)
    actions = ('approve_comments', 'hide_comments')
    fieldsets = (
        ('评论内容', {'fields': ('content',)}),
        ('关联对象与审核状态', {'fields': ('active', 'user', 'post', 'parent', 'created_on'), 'classes': ('adm-inspector',)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user__profile', 'post', 'parent')

    @admin.display(description='评论者', ordering='user__username')
    def author_col(self, obj):
        if not obj.user:
            return format_html('<span class="adm-badge adm-badge-outline">已删除用户</span>')
        profile = getattr(obj.user, 'profile', None)
        name = profile.nickname if profile and profile.nickname else obj.user.username
        avatar_url = profile.image.url if profile and profile.image else ''
        if avatar_url:
            return format_html(
                '<span class="adm-user-chip"><img src="{}" alt="">{}</span>',
                avatar_url,
                name,
            )
        return name

    @admin.display(description='评论摘要')
    def short_content(self, obj):
        return Truncator(obj.content).chars(48)

    @admin.display(description='层级')
    def type_badge(self, obj):
        if obj.parent_id:
            return format_html('<span class="adm-badge adm-badge-outline">子回复</span>')
        return format_html('<span class="adm-badge adm-badge-secondary">主评论</span>')

    @admin.display(description='状态', ordering='active')
    def active_badge(self, obj):
        if obj.active:
            return format_html('<span class="adm-badge adm-badge-dot adm-badge-success">正常显示</span>')
        return format_html('<span class="adm-badge adm-badge-dot adm-badge-danger">已屏蔽</span>')

    @admin.action(description='恢复显示所选评论')
    def approve_comments(self, request, queryset):
        updated = queryset.update(active=True)
        self.message_user(request, f'已恢复显示 {updated} 条评论。')

    @admin.action(description='屏蔽隐藏所选评论')
    def hide_comments(self, request, queryset):
        updated = queryset.update(active=False)
        self.message_user(request, f'已屏蔽 {updated} 条评论。')
