from django.conf import settings
from django.core.mail import send_mail


def notify_applicant_status_changed(applicant):
    """Email the applicant that the employer changed the status of their application.

    With the default console email backend the message is printed in the terminal that runs the server, so no mail
    server is needed. Returns the number of messages sent (0 or 1).
    """
    if not applicant.user.email:
        return 0
    job = applicant.job
    name = applicant.user.get_full_name() or applicant.user.email
    lines = [
        f"Hello {name},",
        "",
        f'The status of your application for "{job.title}" at {job.company.name} is now: {applicant.get_status}.',
    ]
    if applicant.comment:
        lines += ["", "Message from the employer:", applicant.comment]
    lines += ["", "Sondhan", "Skill-first hiring"]
    try:
        return send_mail(
            subject=f"Sondhan: your application for {job.title} is {applicant.get_status}",
            message="\n".join(lines),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[applicant.user.email],
        )
    except Exception:
        # A mail outage must never block the employer's status change.
        return 0
