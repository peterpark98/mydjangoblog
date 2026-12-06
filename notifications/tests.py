from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from blog.models import Post, Comment
from .models import Notification


class NotificationFlowTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_user('author', 'a@example.com', 'Pass123456!')
        self.commenter = User.objects.create_user('commenter', 'c@example.com', 'Pass123456!')
        self.post = Post.objects.create(
            title='通知系统测试文章',
            author=self.author,
            content='<p>Hello</p>',
            status='published',
        )

    def test_notifications_created_marked_read_and_cleaned_on_target_delete(self):
        """他人评论与回复应生成通知、访问列表自动标为已读，且删除目标对象时级联清理通知。"""
        # 自己评论自己不产生通知
        Comment.objects.create(post=self.post, user=self.author, content='自评')
        self.assertEqual(Notification.objects.count(), 0)

        # 他人评论文章产生通知
        c1 = Comment.objects.create(post=self.post, user=self.commenter, content='好文章！')
        self.assertEqual(Notification.objects.filter(recipient=self.author, read=False).count(), 1)

        # 作者回复读者评论，为读者产生通知
        c2 = Comment.objects.create(post=self.post, user=self.author, parent=c1, content='谢谢支持！')
        self.assertEqual(Notification.objects.filter(recipient=self.commenter, read=False).count(), 1)

        # 匿名/后台创建的无用户评论不会导致信号崩溃
        Comment.objects.create(post=self.post, user=None, content='系统留言')

        # 作者访问通知页后未读数归零
        self.client.force_login(self.author)
        resp = self.client.get(reverse('notifications:notification_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, '通知系统测试文章')
        self.assertEqual(Notification.objects.filter(recipient=self.author, read=False).count(), 0)

        # 硬删除回复评论与文章时，GenericRelation 应自动清理关联通知
        c2.delete()
        self.assertEqual(Notification.objects.filter(recipient=self.commenter).count(), 0)
        self.post.delete()
        self.assertEqual(Notification.objects.filter(recipient=self.author).count(), 0)
