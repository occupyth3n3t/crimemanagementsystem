from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render

from .forms import BootstrapAuthenticationForm, ProfileUpdateForm, UserUpdateForm
from .models import Profile


class UserLoginView(LoginView):
    template_name = 'account/login.html'
    authentication_form = BootstrapAuthenticationForm


class UserLogoutView(LogoutView):
    next_page = 'login'


@login_required
def profile(request):
    profile_obj, _created = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST, request.FILES, instance=profile_obj)
        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('profile')
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=profile_obj)

    return render(
        request,
        'account/profile.html',
        {
            'u_form': u_form,
            'p_form': p_form,
            'profile': profile_obj,
        },
    )
