from django import forms
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.forms import (
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from accounts.models import User

GENDER_CHOICES = (("male", _("Male")), ("female", _("Female")), ("prefer_not_to_say", _("Prefer not to say")))

# Longest password accepted anywhere. Stops absurdly long input from being hashed.
MAX_PASSWORD_LENGTH = 128


class PasswordLengthMixin:
    """Reject passwords longer than MAX_PASSWORD_LENGTH on the registration forms."""

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if email and User.objects.filter(email__iexact=email).exclude(pk=getattr(self.instance, "pk", None)).exists():
            raise forms.ValidationError(_("A user with that email already exists."))
        return email

    def clean_password1(self):
        password = self.cleaned_data.get("password1")
        if password and len(password) > MAX_PASSWORD_LENGTH:
            raise forms.ValidationError(
                _("Password must be at most %(max)d characters") % {"max": MAX_PASSWORD_LENGTH}
            )
        return password


class EmployeeRegistrationForm(PasswordLengthMixin, UserCreationForm):
    # gender = forms.MultipleChoiceField(widget=forms.CheckboxSelectMultiple, choices=GENDER_CHOICES)
    first_name = forms.CharField(required=True)
    last_name = forms.CharField(required=True)

    def __init__(self, *args, **kwargs):
        super(EmployeeRegistrationForm, self).__init__(*args, **kwargs)
        self.fields["gender"].required = True
        self.fields["first_name"].label = _("First name")
        self.fields["last_name"].label = _("Last name")
        self.fields["password1"].label = _("Password")
        self.fields["password2"].label = _("Confirm password")

        # self.fields['gender'].widget = forms.CheckboxInput()

        self.fields["first_name"].widget.attrs.update({"placeholder": "Enter First Name"})
        self.fields["last_name"].widget.attrs.update({"placeholder": "Enter Last Name"})
        self.fields["email"].widget.attrs.update({"placeholder": "Enter Email"})
        self.fields["password1"].widget.attrs.update({"placeholder": "Enter Password"})
        self.fields["password2"].widget.attrs.update({"placeholder": "Confirm Password"})

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "password1", "password2", "gender"]
        error_messages = {
            "first_name": {"required": "First name is required", "max_length": "Name is too long"},
            "last_name": {"required": "Last name is required", "max_length": "Last Name is too long"},
            "gender": {"required": "Gender is required"},
        }

    def clean_gender(self):
        gender = self.cleaned_data.get("gender")
        if not gender:
            raise forms.ValidationError(_("Gender is required"))
        return gender

    def save(self, commit=True):
        user = super(UserCreationForm, self).save(commit=False)
        user.role = "employee"
        if commit:
            user.save()
        return user


class EmployerRegistrationForm(PasswordLengthMixin, UserCreationForm):
    first_name = forms.CharField(required=True)
    last_name = forms.CharField(required=True)

    def __init__(self, *args, **kwargs):
        super(EmployerRegistrationForm, self).__init__(*args, **kwargs)
        self.fields["first_name"].label = _("Company name")
        self.fields["last_name"].label = _("Company address")
        self.fields["password1"].label = _("Password")
        self.fields["password2"].label = _("Confirm password")

        self.fields["first_name"].widget.attrs.update({"placeholder": "Enter Company Name"})
        self.fields["last_name"].widget.attrs.update({"placeholder": "Enter Company Address"})
        self.fields["email"].widget.attrs.update({"placeholder": "Enter Email"})
        self.fields["password1"].widget.attrs.update({"placeholder": "Enter Password"})
        self.fields["password2"].widget.attrs.update({"placeholder": "Confirm Password"})

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "password1", "password2"]
        error_messages = {
            "first_name": {"required": "First name is required", "max_length": "Name is too long"},
            "last_name": {"required": "Last name is required", "max_length": "Last Name is too long"},
        }

    def save(self, commit=True):
        user = super(UserCreationForm, self).save(commit=False)
        user.role = "employer"
        if commit:
            user.save()
        return user


class UserLoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(
        label="Password", strip=False, max_length=MAX_PASSWORD_LENGTH, widget=forms.PasswordInput
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = None
        self.fields["email"].widget.attrs.update({"placeholder": "Enter Email"})
        self.fields["password"].widget.attrs.update({"placeholder": "Enter Password"})

    def clean(self, *args, **kwargs):
        email = self.cleaned_data.get("email")
        password = self.cleaned_data.get("password")

        if email and password:
            self.user = authenticate(email=email, password=password)

            if self.user is None:
                raise forms.ValidationError(_("Wrong email or password."))

        return super(UserLoginForm, self).clean(*args, **kwargs)

    def get_user(self):
        return self.user


class EmployeeProfileUpdateForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(EmployeeProfileUpdateForm, self).__init__(*args, **kwargs)
        self.fields["first_name"].widget.attrs.update({"placeholder": "Enter First Name"})
        self.fields["last_name"].widget.attrs.update({"placeholder": "Enter Last Name"})
        self.fields["avatar"].widget.attrs.update({"class": "form-control-file"})

    class Meta:
        model = User
        fields = [
            "first_name", "last_name", "gender", "skills", "avatar", "phone", "location",
            "headline", "summary", "experience", "education", "portfolio_url",
            "preferred_type", "preferred_workplace", "preferred_location", "profile_public", "years_experience",
        ]
        labels = {"skills": _("Skills (comma separated)"), "avatar": _("Profile photo")}
        widgets = {"skills": forms.TextInput(attrs={"placeholder": "e.g. python, django, sql"})}

    def clean_skills(self):
        skills = [part.strip() for part in self.cleaned_data.get("skills", "").split(",") if part.strip()]
        if len(skills) > 30:
            raise forms.ValidationError(_("Enter at most 30 skills"))
        if any(len(skill) > 40 for skill in skills):
            raise forms.ValidationError(_("Each skill must be 40 characters or less"))
        return ", ".join(skills)

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if avatar:
            if avatar.size > 2 * 1024 * 1024:
                raise forms.ValidationError(_("Image must be smaller than 2 MB"))
            if not avatar.content_type.startswith("image/"):
                raise forms.ValidationError(_("File must be an image"))
        return avatar


class EmployerProfileUpdateForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(EmployerProfileUpdateForm, self).__init__(*args, **kwargs)
        self.fields["first_name"].widget.attrs["placeholder"] = "Company name"
        self.fields["last_name"].widget.attrs["placeholder"] = "Company address"
        self.fields["first_name"].label = _("Company name")
        self.fields["last_name"].label = _("Company address")
        self.fields["avatar"].widget.attrs.update({"class": "form-control-file"})

    class Meta:
        model = User
        fields = ["first_name", "last_name", "avatar", "phone", "location", "headline", "summary", "portfolio_url"]
        labels = {"avatar": _("Profile photo")}

    def clean_avatar(self):
        avatar = self.cleaned_data.get("avatar")
        if avatar:
            if avatar.size > 2 * 1024 * 1024:
                raise forms.ValidationError(_("Image must be smaller than 2 MB"))
            if not avatar.content_type.startswith("image/"):
                raise forms.ValidationError(_("File must be an image"))
        return avatar


class SondhanPasswordResetForm(PasswordResetForm):
    """Password reset mail with the extra context our email templates use."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget.attrs.update(
            {"placeholder": "Enter your email", "autocomplete": "email"}
        )

    def send_mail(
        self,
        subject_template_name,
        email_template_name,
        context,
        from_email,
        to_email,
        html_email_template_name=None,
    ):
        user = context["user"]
        timeout = getattr(settings, "PASSWORD_RESET_TIMEOUT", 259200)
        context = {
            **context,
            "recipient_name": user.get_full_name() or user.email,
            "email_address": user.email,
            "expiry_days": max(1, timeout // 86400),
            "reset_url": (
                f"{context['protocol']}://{context['domain']}"
                + reverse(
                    "accounts:password-reset-confirm",
                    kwargs={"uidb64": context["uid"], "token": context["token"]},
                )
            ),
        }
        super().send_mail(
            subject_template_name,
            email_template_name,
            context,
            from_email,
            to_email,
            html_email_template_name=html_email_template_name,
        )


class SondhanSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("new_password1", "new_password2"):
            self.fields[name].widget.attrs.update(
                {"placeholder": self.fields[name].label, "autocomplete": "new-password"}
            )


class SondhanPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].widget.attrs.update(
            {"placeholder": self.fields["old_password"].label, "autocomplete": "current-password"}
        )
        for name in ("new_password1", "new_password2"):
            self.fields[name].widget.attrs.update(
                {"placeholder": self.fields[name].label, "autocomplete": "new-password"}
            )
