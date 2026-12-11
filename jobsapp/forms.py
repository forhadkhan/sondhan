from datetime import datetime

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from categories.models import Category
from tags.models import Tag
from jobsapp.models import APPLICANT_STATUS_CHOICES, Applicant, Company, Job
from resume_cv.models import ResumeCv


def validate_salary_range(salary_min, salary_max):
    if salary_min is not None and salary_max is not None and salary_min > salary_max:
        raise ValidationError(_("Minimum salary cannot be higher than maximum salary."))


def validate_deadline(value, instance=None):
    """Deadline must be future, except an unchanged past deadline kept on edit."""
    if value is None:
        return value
    if instance is not None and getattr(instance, "pk", None):
        try:
            old = Job.objects.filter(pk=instance.pk).values_list("application_deadline", flat=True).first()
        except Exception:
            old = None
        if old is not None and value == old:
            return value
    if value.date() < datetime.now().date():
        raise ValidationError(_("Application deadline can't be before today."))
    return value


class CreateJobForm(forms.ModelForm):
    must_have_tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all().order_by("name"), required=False,
        label=_("Must-have skills"), widget=forms.SelectMultiple(attrs={"class": "form-control"}),
    )
    class Meta:
        model = Job
        exclude = ("user", "created_at", "updated_at", "slug", "filled", "is_featured", "views_count", "filled_count")
        labels = {
            "application_deadline": _("Application deadline"),
            "workplace_type": _("Workplace type"),
            "experience_level": _("Experience level"),
            "salary_currency": _("Salary currency"),
            "salary_period": _("Salary period"),
            "company": _("Company profile"),
            "category": _("Category"),
            "salary": _("Salary"),
            "salary_min": _("Salary minimum"),
            "salary_max": _("Salary maximum"),
            "vacancy": _("Openings"),
        }
        help_texts = {
            "website": _("Optional external apply URL. When set, candidates also see this link."),
            "screening_questions": _("One screening question per line (optional)."),
        }
        widgets = {
            "workplace_type": forms.Select(attrs={"class": "form-control"}),
            "experience_level": forms.Select(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-control"}),
            "salary_period": forms.Select(attrs={"class": "form-control"}),
            "application_deadline": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "category": forms.Select(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"rows": 5, "class": "form-control"}),
            "responsibilities": forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
            "requirements": forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
            "screening_questions": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
            "website": forms.URLInput(attrs={"class": "form-control", "placeholder": "https://example.com/apply"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._user = user
        self.fields["company"].required = True
        if "tags" in self.fields:
            self.fields["tags"].required = False
        self.fields["company"].empty_label = _("Select a company")
        self.fields["company"].widget.attrs["class"] = "form-control"
        if user is not None:
            self.fields["company"].queryset = Company.objects.filter(user=user)
        self.fields["category"].required = True
        self.fields["category"].queryset = Category.objects.all().order_by("name")
        self.fields["category"].empty_label = _("Select a category")
        self.fields["salary_currency"].widget = forms.Select(
            choices=[("BDT", "BDT"), ("USD", "USD"), ("EUR", "EUR"), ("GBP", "GBP"), ("INR", "INR")],
            attrs={"class": "form-control"},
        )
        for name in ("title", "location", "type", "salary", "vacancy", "salary_min", "salary_max"):
            if name in self.fields:
                self.fields[name].widget.attrs["class"] = "form-control"
        # Untouched salary must not prefill 0 in templates that use form.salary.
        if not self.is_bound and not self.instance.pk and "salary" in self.fields:
            self.fields["salary"].initial = None

    def clean(self):
        cleaned = super().clean()
        validate_salary_range(cleaned.get("salary_min"), cleaned.get("salary_max"))
        return cleaned

    def clean_application_deadline(self):
        date = self.cleaned_data["application_deadline"]
        return validate_deadline(date, instance=self.instance)

    def clean_salary(self):
        value = self.cleaned_data.get("salary")
        return 0 if value is None else value

    def clean_tags(self):
        tags = self.cleaned_data.get("tags")
        if tags is not None and len(tags) > 6:
            raise forms.ValidationError(_("You can't add more than 6 tags."))
        return tags

    def save(self, commit=True):
        job = super().save(commit=False)
        if commit:
            job.save()
            # Clear-then-set so removed skills really disappear (save_m2m semantics).
            if "tags" in self.cleaned_data:
                job.tags.set(self.cleaned_data["tags"])
            if "must_have_tags" in self.cleaned_data:
                job.must_have_tags.set(self.cleaned_data["must_have_tags"])

            def _save_m2m(job=job):
                job.tags.set(self.cleaned_data.get("tags", []))
                job.must_have_tags.set(self.cleaned_data.get("must_have_tags", []))

            self.save_m2m = _save_m2m
        return job


class ApplyJobForm(forms.ModelForm):
    """Seeker side of applying. The job always comes from the URL, never the body."""

    class Meta:
        model = Applicant
        fields = ("cover_letter", "resume", "resume_file", "screening_answers")
        widgets = {
            "cover_letter": forms.Textarea(attrs={"rows": 4, "placeholder": "Short cover note (optional)"}),
            "screening_answers": forms.Textarea(attrs={"rows": 3, "placeholder": "Answer the screening questions, one per line (optional)"}),
        }
        labels = {
            "cover_letter": _("Cover note"),
            "resume": _("Choose a built resume"),
            "resume_file": _("Or upload a PDF resume"),
            "screening_answers": _("Screening answers"),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["resume"].queryset = ResumeCv.objects.filter(user=user)
        self.fields["resume"].required = False
        self.fields["resume"].empty_label = _("No built resume")
        self.fields["resume_file"].required = False

    def clean_resume_file(self):
        upload = self.cleaned_data.get("resume_file")
        if upload:
            name = (getattr(upload, "name", "") or "").lower()
            ctype = getattr(upload, "content_type", "") or ""
            if not (name.endswith(".pdf") or ctype == "application/pdf"):
                raise forms.ValidationError(_("Please upload a PDF file."))
            if upload.size > 5 * 1024 * 1024:
                raise forms.ValidationError(_("PDF must be smaller than 5 MB."))
        return upload


class ApplicantResponseForm(forms.ModelForm):
    """Employer response: candidate-visible status/comment plus separate internal fields."""

    status = forms.TypedChoiceField(
        choices=APPLICANT_STATUS_CHOICES, coerce=int,
        error_messages={"invalid_choice": _("Choose a valid status.")},
    )
    comment = forms.CharField(required=False, max_length=1000, widget=forms.Textarea, label=_("Message to candidate"))
    internal_note = forms.CharField(required=False, widget=forms.Textarea, label=_("Internal note (not sent)"))
    interview_at = forms.DateTimeField(required=False, widget=forms.DateTimeInput(attrs={"type": "datetime-local"}), label=_("Interview date/time"))
    interview_place = forms.CharField(required=False, max_length=200, label=_("Interview place"))
    interview_link = forms.URLField(required=False, label=_("Interview link"))

    class Meta:
        model = Applicant
        fields = ("status", "comment", "internal_note", "interview_at", "interview_place", "interview_link")


class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = (
            "name", "tagline", "description", "website", "logo", "cover_image",
            "industry", "headquarters", "size", "culture_benefits", "linkedin_url", "facebook_url",
        )
        labels = {
            "name": _("Company name"),
            "tagline": _("Tagline"),
            "description": _("Company description"),
            "website": _("Company website"),
            "logo": _("Company logo"),
            "cover_image": _("Cover image"),
            "industry": _("Industry"),
            "headquarters": _("Headquarters"),
            "size": _("Company size"),
            "culture_benefits": _("Culture and benefits"),
            "linkedin_url": _("LinkedIn URL"),
            "facebook_url": _("Facebook URL"),
        }
        help_texts = {
            "is_verified": _("Verified badge is granted by an admin."),
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
            "culture_benefits": forms.Textarea(attrs={"rows": 6, "class": "form-control"}),
            "tagline": forms.TextInput(attrs={"class": "form-control"}),
            "headquarters": forms.TextInput(attrs={"class": "form-control"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "industry": forms.TextInput(attrs={"class": "form-control"}),
            "website": forms.URLInput(attrs={"class": "form-control"}),
            "linkedin_url": forms.URLInput(attrs={"class": "form-control"}),
            "facebook_url": forms.URLInput(attrs={"class": "form-control"}),
            "size": forms.Select(attrs={"class": "form-control"}),
        }

    def clean_logo(self):
        logo = self.cleaned_data.get("logo")
        if logo and hasattr(logo, "size"):
            if logo.size > 5 * 1024 * 1024:
                raise ValidationError(_("Logo file size should not exceed 5 MB."))
            if not (getattr(logo, "content_type", "") or "").startswith("image/"):
                raise ValidationError(_("Please upload a valid image file."))
        return logo

    def clean_cover_image(self):
        image = self.cleaned_data.get("cover_image")
        if image and hasattr(image, "size"):
            if image.size > 5 * 1024 * 1024:
                raise ValidationError(_("Cover image size should not exceed 5 MB."))
        return image


class ContactForm(forms.Form):
    """Contact form validation: real email field, length caps, no header injection."""

    name = forms.CharField(max_length=100, label=_("Name"))
    subject = forms.CharField(max_length=150, label=_("Subject"))
    email = forms.EmailField(max_length=254, label=_("Email"))
    message = forms.CharField(
        max_length=5000, label=_("Message"), widget=forms.Textarea(attrs={"rows": 6})
    )
    # Honeypot: humans never see or fill this; bots that do get silently dropped.
    company_website = forms.CharField(required=False, max_length=200)

    def _strip_line_breaks(self, value):
        return " ".join(str(value or "").splitlines()).strip() if value else value

    def clean_name(self):
        return self._strip_line_breaks(self.cleaned_data.get("name"))

    def clean_subject(self):
        return self._strip_line_breaks(self.cleaned_data.get("subject"))

    def clean_email(self):
        return self._strip_line_breaks(self.cleaned_data.get("email"))
