from django.contrib import admin
from django.contrib.admin.apps import AdminConfig
from django.db.models import Sum


class BlogAdminSite(admin.AdminSite):
    site_header = "Jiewen's Blog · 创作控制台"
    site_title = "创作控制台 · Jiewen's Blog"
    index_title = "站点总览与内容管理"
    enable_nav_sidebar = True

    def index(self, request, extra_context=None):
        from django.contrib.auth.models import User
        from blog.models import Post, Category, Comment
        from notifications.models import Notification

        extra_context = extra_context or {}
        published_posts = Post.objects.filter(status='published').count()
        draft_posts = Post.objects.filter(status='draft').count()
        total_views = Post.objects.aggregate(total=Sum('views'))['total'] or 0
        active_comments = Comment.objects.filter(active=True).count()
        total_categories = Category.objects.count()
        total_users = User.objects.count()
        unread_notifications = Notification.objects.filter(read=False).count()

        recent_posts = (
            Post.objects.select_related('author__profile', 'category')
            .order_by('-updated')[:6]
        )
        recent_comments = (
            Comment.objects.select_related('user__profile', 'post')
            .order_by('-created_on')[:5]
        )

        extra_context.update(
            {
                'dashboard_stats': {
                    'published_posts': published_posts,
                    'draft_posts': draft_posts,
                    'total_views': total_views,
                    'active_comments': active_comments,
                    'total_categories': total_categories,
                    'total_users': total_users,
                    'unread_notifications': unread_notifications,
                },
                'recent_posts': recent_posts,
                'recent_comments': recent_comments,
            }
        )
        return super().index(request, extra_context=extra_context)


class BlogAdminConfig(AdminConfig):
    default_site = 'myblog.admin_site.BlogAdminSite'
