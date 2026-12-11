from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from accounts.models import User
from categories.models import Category
from tags.models import Tag

from .manager import JobManager


class JobType(models.TextChoices):
    FULL_TIME = "1", _("Full time")
    PART_TIME = "2", _("Part time")
    INTERNSHIP = "3", _("Internship")


class CompanySize(models.TextChoices):
    SIZE_1_10 = "1", _("1-10 employees")
    SIZE_11_50 = "2", _("11-50 employees")
    SIZE_51_200 = "3", _("51-200 employees")
    SIZE_201_500 = "4", _("201-500 employees")
    SIZE_501_1000 = "5", _("501-1000 employees")
    SIZE_1000_PLUS = "6", _("1000+ employees")


class WorkplaceType(models.TextChoices):
    ON_SITE = "on_site", _("On-site")
    REMOTE = "remote", _("Remote")
    HYBRID = "hybrid", _("Hybrid")


class ExperienceLevel(models.TextChoices):
    ENTRY = "entry", _("Entry level")
    MID = "mid", _("Mid level")
    SENIOR = "senior", _("Senior level")
    LEAD = "lead", _("Lead/Staff")


class SalaryPeriod(models.TextChoices):
    MONTH = "month", _("Per month")
    YEAR = "year", _("Per year")
    HOUR = "hour", _("Per hour")


class JobStatus(models.TextChoices):
    DRAFT = "draft", _("Draft")
    PUBLISHED = "published", _("Published")
    CLOSED = "closed", _("Closed")


# Applicant pipeline stages (stored as small integers for compatibility with
# existing rows, templates and API codes; new stages append, never renumber).
APPLICANT_PENDING = 1
APPLICANT_ACCEPTED = 2
APPLICANT_REJECTED = 3
APPLICANT_SHORTLISTED = 4
APPLICANT_INTERVIEW = 5
APPLICANT_OFFER = 6
APPLICANT_HIRED = 7
APPLICANT_WITHDRAWN = 8

APPLICANT_STATUS_CHOICES = [
    (APPLICANT_PENDING, _("Pending")),
    (APPLICANT_SHORTLISTED, _("Shortlisted")),
    (APPLICANT_INTERVIEW, _("Interview")),
    (APPLICANT_OFFER, _("Offer")),
    (APPLICANT_ACCEPTED, _("Accepted")),
    (APPLICANT_HIRED, _("Hired")),
    (APPLICANT_REJECTED, _("Rejected")),
    (APPLICANT_WITHDRAWN, _("Withdrawn")),
]

APPLICANT_STATUS_LABELS = {
    APPLICANT_PENDING: "Pending",
    APPLICANT_ACCEPTED: "Accepted",
    APPLICANT_REJECTED: "Rejected",
    APPLICANT_SHORTLISTED: "Shortlisted",
    APPLICANT_INTERVIEW: "Interview",
    APPLICANT_OFFER: "Offer",
    APPLICANT_HIRED: "Hired",
    APPLICANT_WITHDRAWN: "Withdrawn",
}


class Company(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="companies")
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    tagline = models.CharField(max_length=160, blank=True, null=True)
    description = models.TextField(max_length=1000, blank=True, null=True)
    website = models.URLField(max_length=200, blank=True, null=True)
    logo = models.ImageField(upload_to="company_logos/", blank=True, null=True)
    industry = models.CharField(max_length=100, blank=True, null=True)
    headquarters = models.CharField(max_length=150, blank=True, null=True)
    size = models.CharField(choices=CompanySize.choices, max_length=20, blank=True)
    culture_benefits = models.TextField(blank=True, null=True, help_text="Describe company culture, benefits, and perks")
    is_verified = models.BooleanField(default=False)
    featured = models.BooleanField(default=False, help_text="Feature this company on the homepage")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    linkedin_url = models.URLField(max_length=200, blank=True, null=True)
    facebook_url = models.URLField(max_length=200, blank=True, null=True)
    cover_image = models.ImageField(upload_to="company_covers/", blank=True, null=True)

    class Meta:
        verbose_name_plural = "Companies"
        ordering = ["-featured", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "name"], name="uniq_company_name_per_owner"),
        ]

    def get_absolute_url(self):
        return reverse("jobs:company-detail", args=[self.id])

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.name}-{self.user_id}")
        super().save(*args, **kwargs)


class Job(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="posted_jobs")
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="jobs")
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="jobs",
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=300)
    slug = models.SlugField(max_length=340, blank=True)
    description = models.TextField()
    responsibilities = models.TextField(blank=True)
    requirements = models.TextField(blank=True)
    location = models.CharField(max_length=200)
    type = models.CharField(choices=JobType.choices, max_length=10)
    workplace_type = models.CharField(choices=WorkplaceType.choices, max_length=20, default=WorkplaceType.ON_SITE)
    experience_level = models.CharField(choices=ExperienceLevel.choices, max_length=20, default=ExperienceLevel.ENTRY)
    application_deadline = models.DateTimeField()
    website = models.URLField(max_length=300, null=True, blank=True, help_text="Optional external apply URL")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    filled = models.BooleanField(default=False)
    status = models.CharField(choices=JobStatus.choices, max_length=20, default=JobStatus.PUBLISHED)
    salary = models.IntegerField(default=0, blank=True, validators=[MinValueValidator(0)])
    salary_min = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)]
    )
    salary_max = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)]
    )
    salary_currency = models.CharField(max_length=5, default="BDT")
    salary_period = models.CharField(choices=SalaryPeriod.choices, max_length=10, default=SalaryPeriod.MONTH)
    tags = models.ManyToManyField(Tag)
    vacancy = models.IntegerField(default=1, validators=[MinValueValidator(0), MaxValueValidator(10000)])
    is_featured = models.BooleanField(default=False)
    views_count = models.IntegerField(default=0)
    filled_count = models.IntegerField(default=0)
    # Employer-defined screening questions, one per line; answered at apply time.
    screening_questions = models.TextField(blank=True, default="")
    must_have_tags = models.ManyToManyField(Tag, blank=True, related_name="must_have_jobs")
    min_years_experience = models.PositiveIntegerField(null=True, blank=True)

    objects = JobManager()

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["status", "filled"]),
            models.Index(fields=["type", "workplace_type"]),
            models.Index(fields=["category"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["application_deadline"]),
        ]

    def get_absolute_url(self):
        return reverse("jobs:jobs-detail", args=[self.id])

    @property
    def is_live(self):
        return (
            self.status == JobStatus.PUBLISHED
            and not self.filled
            and self.application_deadline is not None
            and self.application_deadline > timezone.now()
        )

    @property
    def salary_display(self):
        """One primary salary line: the range when either bound is set, else the single figure."""
        currency = self.salary_currency or "BDT"
        period = self.get_salary_period_display() if self.salary_period else ""

        def fmt(value):
            return f"{int(value):,}"

        if self.salary_min is not None or self.salary_max is not None:
            if self.salary_min is not None and self.salary_max is not None:
                amount = f"{fmt(self.salary_min)}-{fmt(self.salary_max)}"
            elif self.salary_min is not None:
                amount = f"From {fmt(self.salary_min)}"
            else:
                amount = f"Up to {fmt(self.salary_max)}"
        elif self.salary:
            amount = fmt(self.salary)
        else:
            return ""
        return f"{currency} {amount} / {period}".strip(" /")

    @property
    def days_until_deadline(self):
        if not self.application_deadline:
            return None
        return (self.application_deadline.date() - timezone.now().date()).days

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.title}-{self.company_id}-{self.user_id}")
        super().save(*args, **kwargs)


class Applicant(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applicants")
    created_at = models.DateTimeField(default=timezone.now)
    # comment stays the employer's message to the candidate (external note).
    comment = models.TextField(blank=True, null=True)
    # Seeker's cover note at apply time (distinct from the employer response above).
    cover_letter = models.TextField(blank=True, default="")
    resume = models.ForeignKey(
        "resume_cv.ResumeCv", on_delete=models.SET_NULL, null=True, blank=True, related_name="applications"
    )
    resume_file = models.FileField(upload_to="application_resumes/", null=True, blank=True)
    # Employer's private note, never sent to the candidate.
    internal_note = models.TextField(blank=True, default="")
    screening_answers = models.TextField(blank=True, default="")
    status = models.SmallIntegerField(default=APPLICANT_PENDING, choices=APPLICANT_STATUS_CHOICES)
    status_changed_at = models.DateTimeField(null=True, blank=True)
    interview_at = models.DateTimeField(null=True, blank=True)
    interview_place = models.CharField(max_length=200, blank=True, default="")
    interview_link = models.URLField(max_length=300, blank=True, default="")

    class Meta:
        ordering = ["id"]
        unique_together = ["user", "job"]

    def __str__(self):
        return self.user.get_full_name()

    @property
    def get_status(self):
        from django.utils.translation import gettext

        return gettext(APPLICANT_STATUS_LABELS.get(self.status, "Rejected"))

    def save(self, *args, **kwargs):
        if self.pk and "status" not in (kwargs.get("update_fields") or []) and (
            kwargs.get("update_fields") is None or "status" in (kwargs.get("update_fields") or [])
        ):
            try:
                old = type(self).objects.get(pk=self.pk)
                if old.status != self.status:
                    self.status_changed_at = timezone.now()
            except type(self).DoesNotExist:
                pass
        super().save(*args, **kwargs)


class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="favorites")
    created_at = models.DateTimeField(default=timezone.now)
    soft_deleted = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "job"], name="uniq_favorite_user_job"),
        ]

    def __str__(self):
        return self.job.title


class Notification(models.Model):
    """In-app notification for a user (application events, invites, follows)."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True, default="")
    url = models.CharField(max_length=300, blank=True, default="")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.title


class SavedSearch(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_searches")
    keywords = models.CharField(max_length=200, blank=True, default="")
    location = models.CharField(max_length=200, blank=True, default="")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    job_type = models.CharField(max_length=10, blank=True, default="")
    workplace_type = models.CharField(max_length=20, blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.keywords or self.location or "Saved search"


class FollowCompany(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="followed_companies")
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="followers")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "company"], name="uniq_follow_user_company")]


class SavedCandidate(models.Model):
    employer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_candidates")
    seeker = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_by_employers")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["employer", "seeker"], name="uniq_saved_candidate")]


class ReportJob(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="reports")
    reason = models.CharField(max_length=200)
    detail = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.job.title}: {self.reason}"
