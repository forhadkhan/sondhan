from django.contrib.auth.models import AbstractUser
from django.db import models
from utils.filename import generate_file_name

from accounts.managers import UserManager

GENDER_CHOICES = [
    ("male", "Male"),
    ("female", "Female"),
]


def user_avatar_path(instance, filename):
    ext = filename.split(".")[-1].lower()
    return f"avatars/{generate_file_name()}.{ext}"


class User(AbstractUser):
    username = None
    role = models.CharField(
        max_length=12, error_messages={"required": "Role must be provided"}
    )
    gender = models.CharField(
        max_length=10, blank=True, null=True, default="", choices=GENDER_CHOICES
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

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def __unicode__(self):
        return self.email

    objects = UserManager()
