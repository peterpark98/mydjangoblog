import os
import re
import time
import uuid
import random
from django.db import models
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericRelation
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.text import slugify
from django_ckeditor_5.fields import CKEditor5Field

from myblog.image_utils import compress_image
from myblog.html_sanitizer import sanitize_rich_text


def post_image_path(instance, filename):
    """生成唯一的文章封面图存储路径：post_images/post_<author>_<ts>_<rand>.<ext>"""
    ext = os.path.splitext(os.path.basename(filename))[1].lower().lstrip('.') or 'jpg'
    timestamp = int(time.time() * 1000)
    random_str = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=6))
    author_id = instance.author_id or 'unknown'
    new_filename = f"post_{author_id}_{timestamp}_{random_str}.{ext}"
    return os.path.join('post_images', new_filename)


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='分类名称')
    slug = models.SlugField(
        max_length=100,
        unique=True,
        allow_unicode=True,
        blank=True,
        verbose_name='Slug',
    )

    class Meta:
        verbose_name = '分类'
        verbose_name_plural = verbose_name
        ordering = ['name']

    def get_absolute_url(self):
        return reverse('blog:category_posts', args=[self.slug])

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name, allow_unicode=True) or f"category-{uuid.uuid4().hex[:6]}"
            slug_candidate = base_slug
            counter = 1
            qs = Category.objects.filter(slug=slug_candidate)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            while qs.exists():
                slug_candidate = f"{base_slug}-{counter}"
                counter += 1
                qs = Category.objects.filter(slug=slug_candidate)
                if self.pk:
                    qs = qs.exclude(pk=self.pk)
            self.slug = slug_candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Post(models.Model):
    STATUS_CHOICES = (
        ('draft', '草稿'),
        ('published', '已发布'),
    )
    title = models.CharField(max_length=200, verbose_name='标题')
    slug = models.SlugField(
        max_length=200,
        unique_for_date='publish',
        allow_unicode=True,
        verbose_name='Slug',
        blank=True,
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='blog_posts',
        verbose_name='作者',
    )
    content = CKEditor5Field('正文', config_name='default')
    publish = models.DateTimeField(default=timezone.now, verbose_name='发布时间')
    created = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='状态',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='posts',
        verbose_name='分类',
    )
    image = models.ImageField(
        upload_to=post_image_path,
        blank=True,
        null=True,
        verbose_name='特色图片',
    )
    views = models.PositiveIntegerField(default=0, verbose_name='浏览量')
    notifications = GenericRelation('notifications.Notification')

    class Meta:
        verbose_name = '文章'
        verbose_name_plural = verbose_name
        ordering = ('-publish',)

    @property
    def reading_time(self) -> int:
        """估算阅读时长（分钟），兼顾中英文阅读速度（约 350 字/分钟，最少 1 分钟）。"""
        plain = re.sub(r'\s+', '', strip_tags(self.content or ''))
        return max(1, round(len(plain) / 350))

    def get_absolute_url(self):
        local_publish_time = timezone.localtime(self.publish)
        return reverse(
            'blog:post_detail',
            args=[
                local_publish_time.year,
                local_publish_time.month,
                local_publish_time.day,
                self.slug,
            ],
        )

    def save(self, *args, **kwargs):
        update_fields = kwargs.get('update_fields')
        if update_fields is None or 'content' in update_fields:
            self.content = sanitize_rich_text(self.content)

        if not self.publish:
            self.publish = timezone.now()

        if not self.slug:
            self.slug = slugify(self.title, allow_unicode=True) or f"post-{uuid.uuid4().hex[:6]}"

        local_pub_date = timezone.localdate(self.publish)
        original_slug = self.slug
        queryset = Post.objects.filter(
            publish__year=local_pub_date.year,
            publish__month=local_pub_date.month,
            publish__day=local_pub_date.day,
            slug=self.slug,
        )
        if self.pk:
            queryset = queryset.exclude(pk=self.pk)

        counter = 1
        while queryset.exists():
            self.slug = f"{original_slug}-{counter}"
            counter += 1
            queryset = Post.objects.filter(
                publish__year=local_pub_date.year,
                publish__month=local_pub_date.month,
                publish__day=local_pub_date.day,
                slug=self.slug,
            )
            if self.pk:
                queryset = queryset.exclude(pk=self.pk)

        if self.image and not getattr(self.image, '_committed', True):
            _, compressed_image_file = compress_image(self.image.file)
            self.image.file = compressed_image_file
            base_name = os.path.splitext(self.image.name)[0]
            self.image.name = f"{base_name}.jpg"

        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Comment(models.Model):
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='文章',
    )
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='comments',
        verbose_name='用户',
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies',
        verbose_name='父评论',
    )
    content = models.TextField(verbose_name='评论内容')
    created_on = models.DateTimeField(verbose_name='评论时间', default=timezone.now)
    active = models.BooleanField(default=True, verbose_name='是否激活')
    notifications = GenericRelation('notifications.Notification')

    class Meta:
        verbose_name = '评论'
        verbose_name_plural = verbose_name
        ordering = ['created_on']

    @property
    def is_soft_deleted(self) -> bool:
        return self.user_id is None

    def get_absolute_url(self):
        return f"{self.post.get_absolute_url()}#comment-{self.pk}"

    def __str__(self):
        return f'对《{self.post.title}》的评论'
