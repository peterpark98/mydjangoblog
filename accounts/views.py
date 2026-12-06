from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.views import View
from django.views.decorators.http import require_POST

from .models import Profile
from .forms import (
    RegistrationForm,
    UserUpdateForm,
    ProfileUpdateForm,
    CustomAuthenticationForm,
    CustomPasswordChangeForm,
)


class RegisterView(View):
    """处理用户注册"""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        form = RegistrationForm()
        return render(request, 'accounts/register.html', {'form': form})

    def post(self, request):
        form = RegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'账户 {username} 创建成功，请登录。')
            return redirect('accounts:login')
        return render(request, 'accounts/register.html', {'form': form})


class CustomLoginView(LoginView):
    """自定义登录视图"""

    template_name = 'accounts/login.html'
    form_class = CustomAuthenticationForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, '欢迎回来，登录成功！')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, '登录失败，请检查您的账号和密码。')
        return super().form_invalid(form)


@require_POST
def logout_view(request):
    """处理用户安全登出（仅允许 POST 请求，防御跨站登出攻击）"""
    logout(request)
    messages.success(request, '您已安全退出登录。')
    return redirect('home')


@login_required
def profile(request):
    """用户个人中心页面"""
    user_profile, _ = Profile.objects.get_or_create(user=request.user)
    editing = False

    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST, request.FILES, instance=user_profile)
        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            messages.success(request, '您的个人资料已成功更新！')
            return redirect('accounts:profile')
        editing = True
        messages.error(request, '保存失败，请检查表单中的错误提示。')
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=user_profile)

    published_count = request.user.blog_posts.filter(status='published').count()
    draft_count = request.user.blog_posts.filter(status='draft').count()

    context = {
        'u_form': u_form,
        'p_form': p_form,
        'editing': editing,
        'published_count': published_count,
        'draft_count': draft_count,
    }
    return render(request, 'accounts/profile.html', context)


@login_required
def change_password(request):
    """修改密码页面"""
    if request.method == 'POST':
        form = CustomPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, '您的密码已成功修改！')
            return redirect('accounts:profile')
        messages.error(request, '密码修改失败，请检查下方提示。')
    else:
        form = CustomPasswordChangeForm(request.user)
    return render(request, 'accounts/change_password.html', {'form': form})
