from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import formats, timezone
from django.utils.translation import gettext as _


def notify_password_changed(user, request=None):
    """Email the user that their password was changed (after a reset or a change).

    Returns the number of messages sent (0 or 1). Failures are swallowed so a
    mail outage never blocks the password change itself.
    """
    if not user.email:
        return 0
    if request is not None:
        account_url = request.build_absolute_uri(reverse("accounts:password-change"))
    else:
        account_url = reverse("accounts:password-change")
    context = {
        "recipient_name": user.get_full_name() or user.email,
        "email_address": user.email,
        "changed_at": formats.date_format(timezone.localtime(), "DATETIME_FORMAT"),
        "account_url": account_url,
        "support_email": "support@sondhan.test",
    }
    text_body = render_to_string("emails/password_changed.txt", context)
    html_body = render_to_string("emails/password_changed.html", context)
    message = EmailMultiAlternatives(
        subject=_("Sondhan: your password was changed"),
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    message.attach_alternative(html_body, "text/html")
    try:
        return message.send()
    except Exception:
        # A mail outage must never block the password change itself.
        return 0


def _send_verify(to_email, user, request, kind):
    from django.core import signing

    token = signing.dumps({"user_id": user.pk, "kind": kind}, salt="sondhan-email-verify")
    path = reverse("accounts:verify-email", kwargs={"token": token})
    url = request.build_absolute_uri(path) if request is not None else path
    context = {
        "recipient_name": user.get_full_name() or user.email,
        "email_address": to_email,
        "account_type_display": "Employer" if user.role == "employer" else "Candidate",
        "verification_url": url,
        "expiry_hours": 24,
        "support_email": "support@sondhan.test",
    }
    try:
        text_body = render_to_string("emails/verify_email.txt", context)
        html_body = render_to_string("emails/verify_email.html", context)
    except Exception:
        return 0
    message = EmailMultiAlternatives(
        subject=_("Sondhan: confirm your email address"),
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to_email],
    )
    message.attach_alternative(html_body, "text/html")
    try:
        return message.send()
    except Exception:
        return 0


def notify_verify_email(user, request=None):
    return _send_verify(user.email, user, request, "verify")


def notify_change_email(user, new_email, request=None):
    return _send_verify(new_email, user, request, "change-email")
