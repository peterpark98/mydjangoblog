import shutil
import tempfile
from io import BytesIO
from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image


TEMP_MEDIA_ROOT = tempfile.mkdtemp()


def _make_image_bytes(mode='RGBA', fmt='PNG', size=(420, 420), color=(80, 120, 200, 180)):
    buf = BytesIO()
    if mode == 'P':
        img = Image.new('RGB', size, (80, 120, 200)).convert('P')
    else:
        img = Image.new(mode, size, color)
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf.getvalue()


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class AccountsFlowTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)
    def test_createsuperuser_then_multiple_registrations_succeed(self):
        """创建超级管理员（无昵称）后，连续注册多个普通用户不应触发 nickname UNIQUE 冲突。"""
        admin = User.objects.create_superuser('admin', 'admin@example.com', 'StrongPass123!')
        self.assertIsNone(admin.profile.nickname)

        resp1 = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'alice',
                'email': 'alice@example.com',
                'nickname': '爱丽丝',
                'password1': 'ComplexPass123!',
                'password2': 'ComplexPass123!',
            },
        )
        self.assertRedirects(resp1, reverse('accounts:login'))

        resp2 = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'bob',
                'email': 'bob@example.com',
                'nickname': '鲍勃',
                'password1': 'ComplexPass123!',
                'password2': 'ComplexPass123!',
            },
        )
        self.assertRedirects(resp2, reverse('accounts:login'))
        self.assertEqual(User.objects.get(username='alice').profile.nickname, '爱丽丝')
        self.assertEqual(User.objects.get(username='bob').profile.nickname, '鲍勃')

    def test_login_required_redirects_to_namespaced_login(self):
        """未登录访问受保护页面应重定向至 /accounts/login/ 而非相对路径 404。"""
        resp = self.client.get(reverse('blog:post_create'), follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, 'accounts/login.html')

    def test_logout_requires_post(self):
        """退出登录接口必须拒绝 GET 请求，防止跨站登出。"""
        user = User.objects.create_user('charlie', 'c@example.com', 'ComplexPass123!')
        self.client.force_login(user)

        get_resp = self.client.get(reverse('accounts:logout'))
        self.assertEqual(get_resp.status_code, 405)

        post_resp = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(post_resp, reverse('home'))

    def test_profile_blocks_username_tampering_and_handles_palette_avatar(self):
        """提交个人资料修改时不能篡改 username，且支持透明/调色板格式头像。"""
        user = User.objects.create_user('david', 'david@example.com', 'ComplexPass123!')
        self.client.force_login(user)

        avatar_bytes = _make_image_bytes(mode='P', fmt='PNG')
        avatar = SimpleUploadedFile('palette.png', avatar_bytes, content_type='image/png')

        resp = self.client.post(
            reverse('accounts:profile'),
            {
                'username': 'hacked_admin',
                'email': 'david_new@example.com',
                'nickname': '大卫',
                'bio': '全栈开发者',
                'location': '杭州',
                'image': avatar,
            },
        )
        self.assertRedirects(resp, reverse('accounts:profile'))
        user.refresh_from_db()
        self.assertEqual(user.username, 'david')
        self.assertEqual(user.email, 'david_new@example.com')
        self.assertEqual(user.profile.nickname, '大卫')

    def test_profile_duplicate_nickname_shows_edit_view(self):
        """昵称冲突校验失败时应保持编辑视图展开，让用户看到报错原因。"""
        u1 = User.objects.create_user('u1', 'u1@example.com', 'ComplexPass123!')
        u1.profile.nickname = '唯一昵称'
        u1.profile.save()

        u2 = User.objects.create_user('u2', 'u2@example.com', 'ComplexPass123!')
        self.client.force_login(u2)

        resp = self.client.post(
            reverse('accounts:profile'),
            {
                'email': 'u2@example.com',
                'nickname': '唯一昵称',
                'bio': '',
                'location': '',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context['editing'])
        self.assertContains(resp, '该昵称已被占用')

    def test_password_reset_complete_flow(self):
        """测试密码重置全链路（请求邮件 -> 邮件页面 -> 链接确认设置新密码 -> 完成页）。"""
        user = User.objects.create_user('resetuser', 'reset@example.com', 'OldPassword123!')

        resp = self.client.post(reverse('accounts:password_reset'), {'email': 'reset@example.com'}, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, 'accounts/password_reset_done.html')
        self.assertEqual(len(mail.outbox), 1)

        body = mail.outbox[0].body
        reset_path = [line.strip() for line in body.splitlines() if '/accounts/reset/' in line][0]
        # 提取相对路径
        path_only = '/accounts/reset/' + reset_path.split('/accounts/reset/', 1)[1]

        confirm_get = self.client.get(path_only, follow=True)
        self.assertEqual(confirm_get.status_code, 200)
        self.assertTemplateUsed(confirm_get, 'accounts/password_reset_confirm.html')

        confirm_post = self.client.post(
            confirm_get.request['PATH_INFO'],
            {
                'new_password1': 'BrandNewPass456!',
                'new_password2': 'BrandNewPass456!',
            },
            follow=True,
        )
        self.assertEqual(confirm_post.status_code, 200)
        self.assertTemplateUsed(confirm_post, 'accounts/password_reset_complete.html')
        user.refresh_from_db()
        self.assertTrue(user.check_password('BrandNewPass456!'))
