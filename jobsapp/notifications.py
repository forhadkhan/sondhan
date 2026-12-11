"""Multipart email + in-app notifications for the hiring loop.

Every sender returns the number of messages sent (0 or 1) and never raises:
a mail outage must not block the action that triggered it, but callers that
promise the user "email sent" must check the return value.
"""

import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import get_template, render_to_string
from django.urls import reverse
from django.utils.translation import gettext as _

logger = logging.getLogger(__name__)


def create_notification(user, title, body="", url=""):
    from .models import Notification

    if user is None or not getattr(user, "pk", None):
        return None
    return Notification.objects.create(user=user, title=title, body=body, url=url)


def _send(to_email, subject, base, context):
    if not to_email:
        return 0
    context = {**context, "support_email": "support@sondhan.test", "site_url": getattr(settings, "SITE_URL", "")}
    try:
        text_body = render_to_string(f"emails/{base}.txt", context)
    except Exception:
        logger.exception("Email template %s.txt missing", base)
        return 0
    try:
        html_body = render_to_string(f"emails/{base}.html", context)
    except Exception:
        html_body = None
    message = EmailMultiAlternatives(subject=subject, body=text_body, from_email=settings.DEFAULT_FROM_EMAIL, to=[to_email])
    if html_body:
        message.attach_alternative(html_body, "text/html")
    try:
        return message.send()
    except Exception:
        logger.exception("Failed to send %s email to %s", base, to_email)
        return 0


def _abs(request, url):
    if request is not None and url:
        try:
            return request.build_absolute_uri(url)
        except Exception:
            return url
    return url


def _status_key(status):
    return {2: "accepted", 7: "accepted", 3: "rejected"}.get(status, "pending")


def notify_applicant_status_changed(applicant, request=None):
    job = applicant.job
    applications_url = _abs(request, reverse("jobs:employee-my-applications"))
    context = {
        "recipient_name": applicant.user.get_full_name() or applicant.user.email,
        "job_title": job.title,
        "company_name": job.company.name,
        "status_label": applicant.get_status,
        "status_key": _status_key(applicant.status),
        "employer_comment": applicant.comment or "",
        "applications_url": applications_url,
    }
    sent = _send(
        applicant.user.email,
        _("Sondhan: your application for %(title)s is %(status)s") % {"title": job.title, "status": applicant.get_status},
        "application_status",
        context,
    )
    create_notification(
        applicant.user,
        _("Application update: %(title)s") % {"title": job.title},
        _("Status is now %(status)s.") % {"status": applicant.get_status},
        reverse("jobs:employee-my-applications"),
    )
    return sent


def notify_application_submitted(applicant, request=None):
    job = applicant.job
    context = {
        "recipient_name": applicant.user.get_full_name() or applicant.user.email,
        "job_title": job.title,
        "company_name": job.company.name,
        "applied_at": applicant.created_at,
        "applications_url": _abs(request, reverse("jobs:employee-my-applications")),
    }
    return _send(applicant.user.email, _("Sondhan: application submitted for %(title)s") % {"title": job.title}, "application_submitted", context)


def notify_new_application(applicant, request=None):
    job = applicant.job
    from .matching import parse_skills, skill_match

    required = [t.name for t in job.tags.all()]
    percent, matched, _missing = skill_match(required, parse_skills(applicant.user.skills))
    review_url = reverse("jobs:applied-applicant-view", kwargs={"job_id": job.id, "applicant_id": applicant.id})
    applicants_url = reverse("jobs:employer-dashboard-applicants", kwargs={"job_id": job.id})
    context = {
        "recipient_name": job.user.get_full_name() or job.user.email,
        "applicant_name": applicant.user.get_full_name() or applicant.user.email,
        "job_title": job.title,
        "company_name": job.company.name,
        "match_percent": percent,
        "matched_skills": matched,
        "application_review_url": _abs(request, review_url),
        "applicants_url": _abs(request, applicants_url),
    }
    sent = _send(job.user.email, _("Sondhan: new application for %(title)s") % {"title": job.title}, "new_application", context)
    create_notification(
        job.user,
        _("New application for %(title)s") % {"title": job.title},
        _("%(name)s applied.") % {"name": context["applicant_name"]},
        applicants_url,
    )
    return sent


def notify_job_filled(job, request=None):
    context = {
        "recipient_name": job.user.get_full_name() or job.user.email,
        "job_title": job.title,
        "company_name": job.company.name,
        "jobs_url": _abs(request, reverse("jobs:jobs")),
    }
    return _send(job.user.email, _("Sondhan: %(title)s is filled") % {"title": job.title}, "job_filled", context)


def notify_deadline_reminder(job, request=None):
    if not job.user.email:
        return 0
    context = {
        "recipient_name": job.user.get_full_name() or job.user.email,
        "job_title": job.title,
        "company_name": job.company.name,
        "deadline_at": job.application_deadline,
        "days_left": job.days_until_deadline,
        "job_url": _abs(request, reverse("jobs:jobs-detail", kwargs={"id": job.id})),
    }
    return _send(job.user.email, _("Sondhan: deadline approaching for %(title)s") % {"title": job.title}, "deadline_reminder", context)
