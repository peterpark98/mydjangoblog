from django.db.models.signals import post_save
from django.dispatch import receiver
from blog.models import Comment
from .models import Notification


@receiver(post_save, sender=Comment)
def create_notification_on_comment(sender, instance, created, **kwargs):
    """在新建评论或回复时安全生成站内通知（跳过匿名/软删除用户与自评自回）。"""
    if not created or not instance.user_id:
        return

    comment = instance

    if comment.parent_id is None:
        post_author_id = comment.post.author_id
        if post_author_id and comment.user_id != post_author_id:
            Notification.objects.create(
                recipient_id=post_author_id,
                actor=comment.user,
                verb='评论了你的文章',
                target=comment.post,
            )
    else:
        parent_user_id = comment.parent.user_id if comment.parent else None
        if parent_user_id and comment.user_id != parent_user_id:
            Notification.objects.create(
                recipient_id=parent_user_id,
                actor=comment.user,
                verb='回复了你的评论',
                target=comment,
            )
