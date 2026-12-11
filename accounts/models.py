from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _
from utils.filename import generate_file_name

from accounts.managers import UserManager

ROLE_CHOICES = [
    ("employee", _("Employee")),
    ("employer", _("Employer")),
]

GENDER_CHOICES = [
    ("male", _("Male")),
    ("female", _("Female")),
    ("prefer_not_to_say", _("Prefer not to say")),
]


def user_avatar_path(instance, filename):
    ext = filename.split(".")[-1].lower()
    return f"avatars/{generate_file_name()}.{ext}"


class User(AbstractUser):
    username = None
    role = models.CharField(
        max_length=12, choices=ROLE_CHOICES, default="employee",
        error_messages={"required": "Role must be provided"},
    )
    gender = models.CharField(
        max_length=20, blank=True, null=True, default="", choices=GENDER_CHOICES
    )
    email = models.EmailField(
        unique=True,
        blank=False,
        error_messages={"unique": "A user with that email already exists."},
    )

    # Comma separated skills of a job seeker, e.g. "python, django, sql". Used for the skill-match score.
    skills = models.CharField(max_length=300, blank=True, default="")

    # Optional avatar image
    avatar = models.ImageField(upload_to=user_avatar_path, blank=True, null=True)

    # Profile fields an employer can hire from (also feed the apply flow).
    phone = models.CharField(max_length=30, blank=True, default="")
    location = models.CharField(max_length=150, blank=True, default="")
    headline = models.CharField(max_length=160, blank=True, default="")
    summary = models.TextField(blank=True, default="")
    experience = models.TextField(blank=True, default="")
    education = models.TextField(blank=True, default="")
    portfolio_url = models.URLField(max_length=300, blank=True, default="")
    # Job preferences captured at onboarding; feed alerts/recommendations.
    preferred_type = models.CharField(max_length=10, blank=True, default="")
    preferred_workplace = models.CharField(max_length=20, blank=True, default="")
    preferred_location = models.CharField(max_length=150, blank=True, default="")
    # Talent-pool visibility is opt-in (candidate search).
    profile_public = models.BooleanField(default=False)
    email_verified = models.BooleanField(default=False)
    pending_email = models.EmailField(max_length=254, blank=True, default="")
    years_experience = models.PositiveIntegerField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    @property
    def profile_completeness(self):
        """0-100 share of key profile fields filled; drives the completeness prompt."""
        fields = [
            self.first_name, self.last_name, self.phone, self.location, self.headline,
            self.summary, self.skills, self.experience, self.education, self.portfolio_url, self.avatar,
        ]
        filled = sum(1 for value in fields if value)
        return round(100 * filled / len(fields)) if fields else 0

    def __unicode__(self):
        return self.email

    objects = UserManager()
