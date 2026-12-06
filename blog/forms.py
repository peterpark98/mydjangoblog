from django import forms
from django.utils.html import strip_tags
from django_ckeditor_5.widgets import CKEditor5Widget
from PIL import Image

from .models import Comment, Post, Category
from myblog.html_sanitizer import sanitize_rich_text


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('content',)
        widgets = {
            'content': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': '写下你的想法，理性交流、友善互动…',
                }
            ),
        }
        labels = {
            'content': '',
        }

    def clean_content(self):
        content = (self.cleaned_data.get('content') or '').strip()
        if not content:
            raise forms.ValidationError('评论内容不能为空。')
        if len(content) > 2000:
            raise forms.ValidationError('评论内容不能超过 2000 字。')
        return content


class SearchForm(forms.Form):
    query = forms.CharField(
        label=False,
        required=False,
        widget=forms.TextInput(
            attrs={
                'class': 'form-control search-input',
                'placeholder': '搜索文章标题或内容…',
                'aria-label': '搜索文章',
            }
        ),
    )


class PostForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.all()
        self.fields['category'].empty_label = '未分类（可选）'
        self.fields['category'].required = False

    class Meta:
        model = Post
        fields = ['title', 'category', 'image', 'content']
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'form-control form-control-lg',
                    'placeholder': '请输入引人入胜的文章标题…',
                }
            ),
            'content': CKEditor5Widget(
                attrs={'class': 'django_ckeditor_5'},
                config_name='default',
            ),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }
        labels = {
            'title': '文章标题',
            'category': '文章分类',
            'image': '封面图片（可选）',
            'content': '文章正文',
        }

    def clean_title(self):
        title = (self.cleaned_data.get('title') or '').strip()
        if not title:
            raise forms.ValidationError('文章标题不能为空。')
        return title

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image and not getattr(image, '_committed', True):
            if getattr(image, 'size', 0) > 10 * 1024 * 1024:
                raise forms.ValidationError('封面图片大小不能超过 10MB。')
            try:
                image.seek(0)
                with Image.open(image) as img:
                    img.verify()
                image.seek(0)
            except Exception as exc:
                raise forms.ValidationError('请上传有效的图片文件。') from exc
        return image

    def clean_content(self):
        raw_content = self.cleaned_data.get('content') or ''
        cleaned = sanitize_rich_text(raw_content)
        has_media = '<img ' in cleaned or '<table' in cleaned or '<pre' in cleaned
        if not strip_tags(cleaned).strip() and not has_media:
            raise forms.ValidationError('文章正文不能为空。')
        return cleaned
