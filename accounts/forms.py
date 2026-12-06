import uuid
from io import BytesIO
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import (
    UserCreationForm,
    AuthenticationForm,
    PasswordChangeForm,
)
from django.core.files.base import ContentFile
from PIL import Image, ImageOps
from .models import Profile
from myblog.image_utils import normalize_to_rgb


class CustomAuthenticationForm(AuthenticationForm):
    """自定义登录表单"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update(
            {'class': 'form-control', 'placeholder': '请输入登录用户名', 'autocomplete': 'username'}
        )
        self.fields['password'].widget.attrs.update(
            {'class': 'form-control', 'placeholder': '请输入密码', 'autocomplete': 'current-password'}
        )


class RegistrationForm(UserCreationForm):
    """用户注册表单"""

    email = forms.EmailField(
        required=True,
        label='邮箱地址',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': '用于找回密码的常用邮箱'}),
    )
    nickname = forms.CharField(
        max_length=50,
        required=True,
        label='显示昵称',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '在文章与评论中展示的昵称'}),
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'nickname', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '英文/数字组成的登录账号'}),
        }
        labels = {
            'username': '登录账号',
        }
        error_messages = {
            'username': {
                'unique': '已存在一位使用该账号的用户。',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-control', 'placeholder': '请设置登录密码'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control', 'placeholder': '请再次输入登录密码'})

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()

    def clean_nickname(self):
        nickname = (self.cleaned_data.get('nickname') or '').strip()
        if not nickname:
            raise forms.ValidationError('昵称不能为空。')
        if Profile.objects.filter(nickname__iexact=nickname).exists():
            raise forms.ValidationError('该昵称已被占用，请换一个。')
        return nickname

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']

        if commit:
            user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.nickname = self.cleaned_data.get('nickname')
            profile.save()
        return user


class ProfileUpdateForm(forms.ModelForm):
    """用户资料与头像更新表单（前端 Cropper 已完成可视化裁剪，后端统一做安全尺寸规整与重编码）"""

    class Meta:
        model = Profile
        fields = ['nickname', 'bio', 'location', 'birth_date', 'image']
        widgets = {
            'nickname': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '输入您的公开昵称'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': '写几句话介绍一下自己吧…'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '例如：上海 / 深圳'}),
            'birth_date': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'class': 'form-control', 'type': 'date'},
            ),
            'image': forms.FileInput(attrs={'id': 'id_image', 'class': 'd-none', 'accept': 'image/*'}),
        }
        labels = {
            'nickname': '昵称',
            'bio': '个人简介',
            'location': '所在地',
            'birth_date': '出生日期',
            'image': '更换头像',
        }
        error_messages = {
            'nickname': {
                'unique': '该昵称已被占用，请换一个。',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['nickname'].required = True
        if self.instance and self.instance.pk and not self.instance.nickname and not self.is_bound:
            self.initial['nickname'] = self.instance.user.username

    def clean_nickname(self):
        nickname = (self.cleaned_data.get('nickname') or '').strip()
        if not nickname:
            raise forms.ValidationError('昵称不能为空。')
        qs = Profile.objects.filter(nickname__iexact=nickname)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('该昵称已被占用，请换一个。')
        return nickname

    def clean_image(self):
        image_file = self.cleaned_data.get('image')
        if image_file and 'image' in self.changed_data:
            if getattr(image_file, 'size', 0) > 8 * 1024 * 1024:
                raise forms.ValidationError('头像文件大小不能超过 8MB。')
            try:
                image_file.seek(0)
                with Image.open(image_file) as img:
                    img.verify()
                image_file.seek(0)
            except Exception as exc:
                raise forms.ValidationError('请上传有效的图片文件。') from exc
        return image_file

    def save(self, commit=True):
        profile = super().save(commit=False)
        if 'image' in self.changed_data and self.cleaned_data.get('image'):
            image_file = self.cleaned_data['image']
            image_file.seek(0)
            with Image.open(image_file) as raw_img:
                rgb_img = normalize_to_rgb(raw_img)
                avatar_img = ImageOps.fit(rgb_img, (300, 300), Image.Resampling.LANCZOS)
                buffer = BytesIO()
                avatar_img.save(buffer, format='JPEG', quality=90, optimize=True)
            safe_name = f"avatar_{profile.user_id}_{uuid.uuid4().hex[:8]}.jpg"
            profile.image.save(safe_name, ContentFile(buffer.getvalue()), save=False)

        if commit:
            profile.save()
        return profile


class UserUpdateForm(forms.ModelForm):
    """用户账号信息更新表单（服务端强制锁定 username 防止越权篡改）"""

    email = forms.EmailField(
        required=True,
        label='邮箱地址',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': '请输入常用邮箱'}),
    )

    class Meta:
        model = User
        fields = ['username', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
        }
        labels = {
            'username': '用户名（登录账号，不可修改）',
            'email': '邮箱地址',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].disabled = True

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()


class CustomPasswordChangeForm(PasswordChangeForm):
    """自定义密码修改表单"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['old_password'].widget.attrs.update({'class': 'form-control', 'placeholder': '请输入当前密码'})
        self.fields['new_password1'].widget.attrs.update({'class': 'form-control', 'placeholder': '请输入新密码'})
        self.fields['new_password2'].widget.attrs.update({'class': 'form-control', 'placeholder': '请再次确认新密码'})
