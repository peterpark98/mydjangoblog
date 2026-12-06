from django.shortcuts import redirect
from django.contrib import messages
from django.views.generic import ListView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from .models import Notification


class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = 'notifications/notification_list.html'
    context_object_name = 'notifications'
    paginate_by = 12

    def get_queryset(self):
        return (
            self.request.user.notifications.select_related('actor__profile', 'content_type')
            .prefetch_related('target')
            .all()
        )

    def get(self, request, *args, **kwargs):
        unread_qs = Notification.objects.filter(recipient=request.user, read=False)
        self.just_read_ids = set(unread_qs.values_list('id', flat=True))
        response = super().get(request, *args, **kwargs)
        if self.just_read_ids:
            unread_qs.update(read=True)
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['just_read_ids'] = getattr(self, 'just_read_ids', set())
        return context


@login_required
@require_POST
def clear_notifications(request):
    deleted_count, _ = Notification.objects.filter(recipient=request.user).delete()
    if deleted_count:
        messages.success(request, '已清空全部通知消息。')
    return redirect('notifications:notification_list')
