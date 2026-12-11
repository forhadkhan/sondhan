from django.utils.translation import gettext_lazy as _
from django.contrib import auth, messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.cache import cache
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseNotAllowed, HttpResponseRedirect
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import CreateView, FormView

from accounts.forms import *  # noqa: F401,F403
from accounts.forms import (
    SondhanPasswordChangeForm,
    SondhanPasswordResetForm,
    SondhanSetPasswordForm,
)
from accounts.notifications import notify_change_email, notify_password_changed, notify_verify_email
from accounts.models import User


def _safe_next_url(request):
    next_url = request.GET.get("next", "") or request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return next_url
    return ""


def _client_ip(request):
    return request.META.get("REMOTE_ADDR", "unknown")


def _throttle_blocked(key, limit):
    try:
        return (cache.get(key) or 0) >= limit
    except Exception:
        return False


def _throttle_hit(key, window=900):
    try:
        count = (cache.get(key) or 0) + 1
        cache.set(key, count, window)
        return count
    except Exception:
        return 0


class RegisterEmployeeView(CreateView):
    model = User
    form_class = EmployeeRegistrationForm
    template_name = "accounts/register.html"
    success_url = "/"

    extra_context = {"title": "Register", "role": "employee"}

    def get_success_url(self):
        return _safe_next_url(self.request) or reverse_lazy("accounts:onboarding")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return HttpResponseRedirect(self.success_url)
        return super().dispatch(self.request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save(commit=False)
        password = form.cleaned_data.get("password1")
        user.set_password(password)
        user.save()
        self.object = user
        user.backend = "django.contrib.auth.backends.ModelBackend"
        auth.login(self.request, user)
        notify_verify_email(user, self.request)
        return HttpResponseRedirect(self.get_success_url())

    def form_invalid(self, form):
        return self.render_to_response(self.get_context_data(form=form))


class RegisterEmployerView(CreateView):
    model = User
    form_class = EmployerRegistrationForm
    template_name = "accounts/register.html"
    success_url = "/"

    extra_context = {"title": "Register", "role": "employer"}

    def get_success_url(self):
        return _safe_next_url(self.request) or self.success_url

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return HttpResponseRedirect(self.success_url)
        return super().dispatch(self.request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save(commit=False)
        password = form.cleaned_data.get("password1")
        user.set_password(password)
        user.save()
        self.object = user
        user.backend = "django.contrib.auth.backends.ModelBackend"
        auth.login(self.request, user)
        from jobsapp.models import Company as _Company

        _Company.objects.get_or_create(
            user=user, name=user.first_name or "My company",
            defaults={"headquarters": user.last_name or ""},
        )
        notify_verify_email(user, self.request)
        return HttpResponseRedirect(self.get_success_url())

    def form_invalid(self, form):
        return self.render_to_response(self.get_context_data(form=form))


class LoginView(FormView):
    """
    Provides the ability to login as a user with an email and password
    """

    success_url = "/"
    form_class = UserLoginForm
    template_name = "accounts/login.html"

    extra_context = {"title": "Login"}

    def dispatch(self, request, *args, **kwargs):
        if self.request.user.is_authenticated:
            return HttpResponseRedirect(self.get_success_url())
        return super().dispatch(self.request, *args, **kwargs)

    def get_success_url(self):
        next_url = self.request.GET.get("next", "")
        # only follow a next= address that stays on this site (blocks open-redirect phishing links)
        if next_url and url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={self.request.get_host()}, require_https=self.request.is_secure()
        ):
            return next_url
        return self.success_url

    def get_form_class(self):
        return self.form_class

    def post(self, request, *args, **kwargs):
        email = (request.POST.get("email") or "").lower()
        key = f"login-fail:{_client_ip(request)}:{email}"
        if _throttle_blocked(key, 10):
            form = self.get_form()
            form.add_error(None, "Too many attempts. Please wait a few minutes and try again.")
            return self.render_to_response(self.get_context_data(form=form))
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        cache.delete(f"login-fail:{_client_ip(self.request)}:{(form.cleaned_data.get('email') or '').lower()}")
        auth.login(self.request, form.get_user())
        return HttpResponseRedirect(self.get_success_url())

    def form_invalid(self, form):
        """If the form is invalid, render the invalid form."""
        email = (self.request.POST.get("email") or "").lower()
        _throttle_hit(f"login-fail:{_client_ip(self.request)}:{email}")
        return self.render_to_response(self.get_context_data(form=form))


class LogoutView(LoginRequiredMixin, View):
    """
    Log out on POST only: a link (GET) must never change the session.
    """

    def get(self, request, *args, **kwargs):
        return HttpResponseNotAllowed(["POST"])

    def post(self, request, *args, **kwargs):
        auth.logout(request)
        messages.success(request, _("You are now logged out"))
        return redirect("jobs:home")


class SondhanPasswordResetView(auth_views.PasswordResetView):
    form_class = SondhanPasswordResetForm
    template_name = "registration/password_reset_form.html"
    email_template_name = "emails/password_reset.txt"
    html_email_template_name = "emails/password_reset.html"
    subject_template_name = "emails/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password-reset-done")

    def post(self, request, *args, **kwargs):
        key = f"pwreset:{_client_ip(request)}"
        if _throttle_blocked(key, 10):
            form = self.get_form()
            form.add_error(None, "Too many attempts. Please wait a few minutes and try again.")
            return self.render_to_response(self.get_context_data(form=form), status=429)
        _throttle_hit(key, 3600)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        # Use the current host for the reset link instead of the sites
        # framework record, whose seeded domain is a placeholder.
        opts = {
            "use_https": self.request.is_secure(),
            "token_generator": self.token_generator,
            "from_email": self.from_email,
            "email_template_name": self.email_template_name,
            "subject_template_name": self.subject_template_name,
            "request": self.request,
            "html_email_template_name": self.html_email_template_name,
            "extra_email_context": self.extra_email_context,
            "domain_override": self.request.get_host(),
        }
        form.save(**opts)
        return HttpResponseRedirect(self.get_success_url())


class SondhanPasswordResetDoneView(auth_views.PasswordResetDoneView):
    template_name = "registration/password_reset_done.html"


class SondhanPasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    form_class = SondhanSetPasswordForm
    template_name = "registration/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password-reset-complete")

    def form_valid(self, form):
        response = super().form_valid(form)
        notify_password_changed(self.user, self.request)
        return response


class SondhanPasswordResetCompleteView(auth_views.PasswordResetCompleteView):
    template_name = "registration/password_reset_complete.html"


class SondhanPasswordChangeView(auth_views.PasswordChangeView):
    form_class = SondhanPasswordChangeForm
    template_name = "registration/password_change_form.html"
    success_url = reverse_lazy("accounts:password-change-done")

    def form_valid(self, form):
        response = super().form_valid(form)
        notify_password_changed(self.request.user, self.request)
        return response


class SondhanPasswordChangeDoneView(auth_views.PasswordChangeDoneView):
    template_name = "registration/password_change_done.html"


class OnboardingView(LoginRequiredMixin, View):
    """Three-step seeker setup after registration: skills, resume, preferences."""

    template_name = "accounts/onboarding.html"

    def get(self, request):
        if getattr(request.user, "role", "") != "employee":
            return HttpResponseRedirect(self.request.GET.get("next") or "/")
        return render(request, self.template_name, {"next": _safe_next_url(request)})

    def post(self, request):
        user = request.user
        if getattr(user, "role", "") == "employee":
            user.skills = (request.POST.get("skills") or user.skills or "")[:300]
            user.phone = (request.POST.get("phone") or user.phone or "")[:30]
            user.location = (request.POST.get("location") or user.location or "")[:150]
            user.preferred_type = (request.POST.get("preferred_type") or "")[:10]
            user.preferred_workplace = (request.POST.get("preferred_workplace") or "")[:20]
            user.preferred_location = (request.POST.get("preferred_location") or "")[:150]
            user.save(update_fields=["skills", "phone", "location", "preferred_type", "preferred_workplace", "preferred_location"])
            messages.success(request, _("Profile saved. You can update it any time."))
        return HttpResponseRedirect(_safe_next_url(request) or reverse_lazy("jobs:home"))


def verify_email(request, token):
    try:
        payload = signing.loads(token, salt="sondhan-email-verify", max_age=86400)
    except Exception:
        messages.error(request, _("This link is invalid or has expired."))
        return redirect("accounts:login")
    user = User.objects.filter(pk=payload.get("user_id")).first()
    if user is None:
        messages.error(request, _("This link is invalid or has expired."))
        return redirect("accounts:login")
    if payload.get("kind") == "change-email" and user.pending_email:
        new_email = user.pending_email.strip().lower()
        if User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():
            messages.error(request, _("That email is already in use."))
        else:
            user.email = new_email
            user.email_verified = True
            messages.success(request, _("Email address updated."))
        user.pending_email = ""
        user.save(update_fields=["email", "email_verified", "pending_email"])
    else:
        user.email_verified = True
        user.save(update_fields=["email_verified"])
        messages.success(request, _("Email address confirmed."))
    if request.user.is_authenticated and request.user.pk == user.pk:
        return redirect("jobs:home")
    return redirect("accounts:login")


@login_required
def resend_verify_email(request):
    if not request.user.email_verified:
        notify_verify_email(request.user, request)
        messages.success(request, _("Verification email sent."))
    return redirect("jobs:home")


@login_required
def request_email_change(request):
    new_email = (request.POST.get("new_email") or "").strip().lower()
    if not new_email or "@" not in new_email:
        messages.error(request, _("Enter a valid email address."))
    elif User.objects.filter(email__iexact=new_email).exclude(pk=request.user.pk).exists():
        messages.error(request, _("That email is already in use."))
    else:
        request.user.pending_email = new_email
        request.user.save(update_fields=["pending_email"])
        notify_change_email(request.user, new_email, request)
        messages.success(request, _("Confirmation sent to the new address. Your current email stays active until you confirm."))
    return redirect("accounts:account-settings")


@login_required
def account_settings(request):
    return render(request, "accounts/account-settings.html", {"user": request.user})


@login_required
def delete_account(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    if (request.POST.get("confirm") or "").strip().lower() != "delete":
        messages.error(request, _("Type DELETE to confirm account deletion."))
        return redirect("accounts:account-settings")
    user = request.user
    auth.logout(request)
    user.delete()
    messages.success(request, _("Account deleted."))
    return redirect("jobs:home")
