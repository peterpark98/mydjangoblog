import os
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from PIL import Image
from myblog.image_utils import normalize_to_rgb


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    nickname = models.CharField(
        max_length=50,
        verbose_name='昵称',
        unique=True,
        null=True,
        blank=True,
        error_messages={
            'unique': '该昵称已被占用，请换一个。',
        },
    )
    bio = models.TextField(max_length=500, blank=True, verbose_name='个人简介')
    location = models.CharField(max_length=50, blank=True, verbose_name='所在地')
    birth_date = models.DateField(null=True, blank=True, verbose_name='出生日期')
    image = models.ImageField(
        default='profile_pics/default.jpg',
        upload_to='profile_pics',
        verbose_name='头像',
    )

    class Meta:
        verbose_name = '用户资料'
        verbose_name_plural = verbose_name

    @property
    def display_name(self) -> str:
        return self.nickname or self.user.username

    def __str__(self):
        return f'{self.user.username} 的资料'

    def save(self, *args, **kwargs):
        if self.nickname == '':
            self.nickname = None
        super().save(*args, **kwargs)

        if (
            self.image
            and 'default.jpg' not in self.image.name
            and hasattr(self.image, 'path')
            and os.path.isfile(self.image.path)
        ):
            with Image.open(self.image.path) as img:
                if img.height > 300 or img.width > 300:
                    rgb_img = normalize_to_rgb(img)
                    rgb_img.thumbnail((300, 300), Image.Resampling.LANCZOS)
                    rgb_img.save(self.image.path, format='JPEG', quality=90, optimize=True)


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """仅在新建 User 时自动初始化关联 Profile，避免每次登录更新 last_login 触发磁盘图片读写。"""
    if created:
        Profile.objects.get_or_create(user=instance)
