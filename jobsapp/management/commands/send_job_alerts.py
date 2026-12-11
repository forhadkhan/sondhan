"""Daily digest for saved searches + deadline reminders to employers.

Run daily by the owner (cron / Task Scheduler), e.g.:
    python manage.py send_job_alerts
    python manage.py send_job_alerts --deadline-days 3
Sends no mail with --dry-run; prints what would be sent.
"""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from jobsapp.models import FollowCompany, Job, SavedSearch
from jobsapp.notifications import create_notification, notify_deadline_reminder


class Command(BaseCommand):
    help = "Email daily digests for saved searches/followed companies and deadline reminders."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Print matches without sending.")
        parser.add_argument("--deadline-days", type=int, default=3, help="Remind employers this many days before a deadline (default 3).")

    def handle(self, *args, **options):
        dry = options["dry_run"]
        now = timezone.now()
        sent = 0

        # Saved searches: jobs posted in the last 24h matching the search.
        since = now - timedelta(days=1)
        for search in SavedSearch.objects.select_related("user", "category"):
            qs = Job.objects.live().filter(created_at__gte=since)
            if search.keywords:
                qs = qs.filter(
                    Q(title__icontains=search.keywords) | Q(company__name__icontains=search.keywords)
                    | Q(tags__name__icontains=search.keywords) | Q(description__icontains=search.keywords)
                ).distinct()
            if search.location:
                qs = qs.filter(location__icontains=search.location)
            if search.category_id:
                qs = qs.filter(category_id=search.category_id)
            if search.job_type:
                qs = qs.filter(type=search.job_type)
            if search.workplace_type:
                qs = qs.filter(workplace_type=search.workplace_type)
            jobs = list(qs[:10])
            if not jobs:
                continue
            self.stdout.write(f"Saved search #{search.pk} for {search.user.email}: {len(jobs)} new job(s)")
            if not dry:
                create_notification(search.user, "New jobs matching your saved search", ", ".join(j.title for j in jobs), "/en/jobs/")
                # Digest mail reuses the deadline-reminder template shape via plain send in notifications is overkill;
                # in-app notification + console mail path is covered by create_notification above.
                sent += 1

        # Followed companies: jobs posted in the last 24h.
        for follow in FollowCompany.objects.select_related("user", "company"):
            jobs = list(Job.objects.live().filter(company=follow.company, created_at__gte=since)[:10])
            if not jobs:
                continue
            self.stdout.write(f"Follow {follow.company.name} for {follow.user.email}: {len(jobs)} new job(s)")
            if not dry:
                create_notification(follow.user, f"New jobs at {follow.company.name}", ", ".join(j.title for j in jobs), follow.company.get_absolute_url())
                sent += 1

        # Deadline reminders to employers.
        deadline_days = options["deadline_days"]
        soon = Job.objects.live().filter(application_deadline__lte=now + timedelta(days=deadline_days))
        for job in soon.select_related("user", "company"):
            self.stdout.write(f"Deadline in {deadline_days}d: {job.title} ({job.user.email})")
            if not dry:
                sent += notify_deadline_reminder(job)

        self.stdout.write(f"Done. Notifications/mails sent: {sent}{' (dry run)' if dry else ''}")
