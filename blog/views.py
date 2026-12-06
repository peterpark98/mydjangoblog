import logging
import os
import uuid
from collections import defaultdict

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import User
from django.contrib.messages.views import SuccessMessageMixin
from django.core.files.storage import default_storage
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Count, F, Q
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from PIL import Image

from .models import Post, Comment, Category
from .forms import CommentForm, SearchForm, PostForm
from myblog.image_utils import compress_image

logger = logging.getLogger(__name__)


def _published_posts_queryset():
    """统一的已发布文章查询集，预加载作者资料、分类并统计激活评论数，消除 N+1 查询。"""
    return (
        Post.objects.filter(status='published')
        .select_related('author__profile', 'category')
        .annotate(comment_count=Count('comments', filter=Q(comments__active=True)))
        .order_by('-publish')
    )


def home(request):
    """博客首页"""
    base_qs = _published_posts_queryset()
    posts = base_qs[:6]
    total_posts = Post.objects.filter(status='published').count()
    total_categories = Category.objects.count()

    context = {
        'posts': posts,
        'total_posts': total_posts,
        'total_categories': total_categories,
    }
    return render(request, 'blog/home.html', context)


def search(request):
    """文章搜索功能（支持分页）"""
    form = SearchForm(request.GET or None)
    query = ''
    results_qs = _published_posts_queryset().none()

    if form.is_valid():
        query = (form.cleaned_data.get('query') or '').strip()
        if query:
            results_qs = _published_posts_queryset().filter(
                Q(title__icontains=query) | Q(content__icontains=query)
            )

    paginator = Paginator(results_qs, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'form': form,
        'query': query,
        'results': page_obj.object_list,
        'page_obj': page_obj,
        'is_paginated': page_obj.has_other_pages(),
        'total_results': paginator.count if query else 0,
    }
    return render(request, 'blog/search_results.html', context)


class PostListView(ListView):
    """全部已发布文章列表"""

    model = Post
    template_name = 'blog/post_list.html'
    context_object_name = 'posts'
    paginate_by = 6

    def get_queryset(self):
        return _published_posts_queryset()


class AuthorPostListView(ListView):
    """指定作者的已发布文章列表"""

    model = Post
    template_name = 'blog/author_posts.html'
    context_object_name = 'posts'
    paginate_by = 6

    def get_queryset(self):
        self.author = get_object_or_404(
            User.objects.select_related('profile'),
            username=self.kwargs['username'],
        )
        return _published_posts_queryset().filter(author=self.author)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['author'] = self.author
        return context


class CategoryPostListView(ListView):
    """指定分类下的已发布文章列表（复用 post_list.html 模板）"""

    model = Post
    template_name = 'blog/post_list.html'
    context_object_name = 'posts'
    paginate_by = 6

    def get_queryset(self):
        self.category = get_object_or_404(Category, slug=self.kwargs['slug'])
        return _published_posts_queryset().filter(category=self.category)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category'] = self.category
        return context


class PostDetailView(DetailView):
    """文章详情与嵌套评论视图"""

    model = Post
    template_name = 'blog/post_detail.html'
    context_object_name = 'post'

    def get_object(self, queryset=None):
        year = self.kwargs.get('year')
        month = self.kwargs.get('month')
        day = self.kwargs.get('day')
        post_slug = self.kwargs.get('post')

        return get_object_or_404(
            Post.objects.select_related('author__profile', 'category'),
            slug=post_slug,
            status='published',
            publish__year=year,
            publish__month=month,
            publish__day=day,
        )

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        Post.objects.filter(pk=self.object.pk).update(views=F('views') + 1)
        self.object.views += 1
        context = self.get_context_data(object=self.object)
        return self.render_to_response(context)

    def _build_flattened_comments(self, post):
        """单次 SQL 查询构建带层级的扁平化评论列表，彻底消除递归 N+1 查询。"""
        all_comments = list(
            post.comments.filter(active=True)
            .select_related('user__profile', 'parent__user__profile')
            .order_by('created_on')
        )
        children_map = defaultdict(list)
        roots = []
        comment_ids = {c.id for c in all_comments}

        for comment in all_comments:
            if comment.parent_id and comment.parent_id in comment_ids:
                children_map[comment.parent_id].append(comment)
            else:
                roots.append(comment)

        flattened = []

        def _walk(nodes, level=0):
            for node in nodes:
                node.level = min(level, 3)
                flattened.append(node)
                if node.id in children_map:
                    _walk(children_map[node.id], level + 1)

        _walk(roots, 0)
        return flattened

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        post = self.object
        comment_list = self._build_flattened_comments(post)

        paginator = Paginator(comment_list, 10)
        page = self.request.GET.get('page')
        try:
            comments = paginator.page(page)
        except PageNotAnInteger:
            comments = paginator.page(1)
        except EmptyPage:
            comments = paginator.page(paginator.num_pages)

        related_qs = _published_posts_queryset().exclude(id=post.id)
        if post.category_id:
            related_posts = list(related_qs.filter(category_id=post.category_id)[:3])
        else:
            related_posts = list(related_qs[:3])

        context['comment_form'] = CommentForm()
        context['comments'] = comments
        context['related_posts'] = related_posts
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        if not request.user.is_authenticated:
            messages.error(request, '请先登录后再发表评论。')
            return redirect(f"{reverse_lazy('accounts:login')}?next={self.object.get_absolute_url()}")

        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = self.object
            comment.user = request.user

            parent_id = request.POST.get('parent_id')
            if parent_id:
                parent_comment = Comment.objects.filter(
                    id=parent_id,
                    post=self.object,
                    active=True,
                ).first()
                if not parent_comment or parent_comment.user_id is None:
                    messages.error(request, '无法回复已删除或不存在的评论。')
                    return HttpResponseRedirect(self.object.get_absolute_url())
                comment.parent = parent_comment

            comment.created_on = timezone.now()
            comment.save()
            messages.success(request, '评论发布成功！')
            return HttpResponseRedirect(f"{self.object.get_absolute_url()}#comment-{comment.pk}")

        first_error = next(iter(form.errors.values()))[0] if form.errors else '评论内容无效，请重新填写。'
        messages.error(request, first_error)
        return HttpResponseRedirect(f"{self.object.get_absolute_url()}#main-comment-form-container")


class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/post_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs.update({'user': self.request.user})
        return kwargs

    def form_valid(self, form):
        form.instance.author = self.request.user
        if 'save_draft' in self.request.POST:
            form.instance.status = 'draft'
            self.object = form.save()
            messages.success(self.request, f'草稿《{self.object.title}》已保存！')
            return redirect('blog:draft_list')

        form.instance.status = 'published'
        response = super().form_valid(form)
        messages.success(self.request, f'新文章《{self.object.title}》已成功发布！')
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = '撰写新文章'
        context['is_editing'] = False
        return context


class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/post_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs.update({'user': self.request.user})
        return kwargs

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

    def form_valid(self, form):
        previous_status = self.get_object().status
        if 'save_draft' in self.request.POST:
            form.instance.status = 'draft'
            self.object = form.save()
            messages.success(self.request, f'草稿《{self.object.title}》已保存更新！')
            return redirect('blog:draft_list')

        form.instance.status = 'published'
        if previous_status == 'draft' and not form.instance.publish:
            form.instance.publish = timezone.now()
        response = super().form_valid(form)
        if previous_status == 'draft':
            messages.success(self.request, f'文章《{self.object.title}》已正式发布！')
        else:
            messages.success(self.request, f'文章《{self.object.title}》已更新！')
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = '编辑文章'
        context['is_editing'] = True
        return context


class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, SuccessMessageMixin, DeleteView):
    model = Post
    template_name = 'blog/post_confirm_delete.html'
    success_message = '文章已成功删除！'

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

    def get_success_url(self):
        if self.object.status == 'draft':
            return reverse_lazy('blog:draft_list')
        return reverse_lazy('home')


@login_required
def delete_comment(request, pk):
    comment_to_delete = get_object_or_404(Comment.objects.select_related('post', 'parent'), pk=pk)
    post_url = comment_to_delete.post.get_absolute_url()

    if comment_to_delete.user != request.user:
        messages.error(request, '您没有权限删除此评论。')
        return redirect(post_url)

    if request.method == 'POST':
        if comment_to_delete.replies.filter(active=True).exists():
            comment_to_delete.content = '[该评论已删除]'
            comment_to_delete.user = None
            comment_to_delete.save(update_fields=['content', 'user'])
            messages.info(request, '评论内容已清除，其下方回复已保留。')
        else:
            parent = comment_to_delete.parent
            comment_to_delete.delete()
            messages.success(request, '评论已成功删除。')

            current_parent = parent
            while current_parent:
                if current_parent.user_id is None and not current_parent.replies.filter(active=True).exists():
                    grandparent = current_parent.parent
                    current_parent.delete()
                    current_parent = grandparent
                else:
                    break

        return redirect(f"{post_url}#comments-title")

    return render(request, 'blog/comment_confirm_delete.html', {'comment': comment_to_delete})


@require_POST
def ckeditor_upload_view(request):
    """
    带登录鉴权、CSRF 保护、文件体积/格式校验与自动压缩的 CKEditor 5 图片上传接口。
    """
    if not request.user.is_authenticated:
        return JsonResponse({'error': {'message': '请先登录后再上传图片。'}}, status=403)

    uploaded_file = request.FILES.get('upload')
    if not uploaded_file:
        return JsonResponse({'error': {'message': '未检测到上传文件。'}}, status=400)

    max_bytes = 10 * 1024 * 1024
    if getattr(uploaded_file, 'size', 0) > max_bytes:
        return JsonResponse({'error': {'message': '上传图片大小不能超过 10MB。'}}, status=400)

    original_ext = os.path.splitext(uploaded_file.name)[1].lower()
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp'}
    if original_ext not in allowed_extensions:
        return JsonResponse({'error': {'message': '不支持的图片格式。'}}, status=400)

    try:
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as verify_img:
            verify_img.verify()
        uploaded_file.seek(0)

        _, compressed_file = compress_image(uploaded_file)
        safe_filename = f"{uuid.uuid4().hex}.jpg"
        save_path = os.path.join('posts', safe_filename)
        actual_filename = default_storage.save(save_path, compressed_file)
        file_url = default_storage.url(actual_filename)
        return JsonResponse({'url': file_url})
    except Exception:
        logger.exception('Failed to process CKEditor uploaded image')
        return JsonResponse({'error': {'message': '图片处理失败，请确认文件未损坏。'}}, status=400)


class DraftListView(LoginRequiredMixin, ListView):
    model = Post
    template_name = 'blog/draft_list.html'
    context_object_name = 'drafts'
    paginate_by = 10

    def get_queryset(self):
        return (
            Post.objects.filter(author=self.request.user, status='draft')
            .select_related('category')
            .order_by('-updated')
        )
