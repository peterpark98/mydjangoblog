from django.db.models import Count, Q
from .models import Category, Post
from .forms import SearchForm


def common_data(request):
    """为全局模板提供分类统计（仅统计已发布文章）、热门文章与搜索框。"""
    categories = (
        Category.objects.annotate(
            post_count=Count('posts', filter=Q(posts__status='published'))
        )
        .order_by('-post_count', 'name')
    )

    popular_posts = (
        Post.objects.filter(status='published')
        .select_related('author__profile', 'category')
        .order_by('-views', '-publish')[:5]
    )

    initial_query = request.GET.get('query', '') if hasattr(request, 'GET') else ''
    search_form = SearchForm(initial={'query': initial_query})

    return {
        'categories': categories,
        'popular_posts': popular_posts,
        'search_form': search_form,
    }
