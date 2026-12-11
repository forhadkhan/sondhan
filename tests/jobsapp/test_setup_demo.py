from io import StringIO

from django.core import mail
from django.core.management import call_command
from django.test import TestCase

from accounts.models import User
from categories.models import Category
from jobsapp.matching import skill_match
from jobsapp.models import Applicant, Company, Job


class SetupDemoCommandTests(TestCase):
    def run_command(self):
        call_command("setup_demo", stdout=StringIO())

    def test_creates_demo_accounts_with_the_demo_password(self):
        self.run_command()
        admin = User.objects.get(email="admin@example.com")
        self.assertTrue(admin.is_superuser and admin.check_password("password"))
        for email in ["employer", "rahim", "sultana", "karim", "nusrat", "tanvir", "mitu", "arif", "farzana"]:
            self.assertTrue(User.objects.get(email=f"{email}@example.com").check_password("password"), email)

    def test_seeded_counts(self):
        self.run_command()
        self.assertEqual(Company.objects.count(), 1)
        self.assertEqual(Job.objects.count(), 5)
        self.assertEqual(Category.objects.filter(jobs__isnull=False).distinct().count(), 4)
        self.assertEqual(User.objects.filter(role="employee").count(), 8)
        self.assertEqual(User.objects.count(), 10)
        self.assertEqual(Applicant.objects.count(), 19)
        self.assertEqual(Applicant.objects.filter(status=1).count(), 12)
        self.assertEqual(Applicant.objects.filter(status=2).count(), 4)
        self.assertEqual(Applicant.objects.filter(status=3).count(), 3)

    def test_running_twice_creates_no_duplicates(self):
        self.run_command()
        before = (Company.objects.count(), Job.objects.count(), User.objects.count(), Applicant.objects.count())
        self.run_command()
        after = (Company.objects.count(), Job.objects.count(), User.objects.count(), Applicant.objects.count())
        self.assertEqual(before, after)

    def test_running_again_keeps_a_status_changed_during_the_demo(self):
        self.run_command()
        applicant = Applicant.objects.get(user__email="rahim@example.com", job__title="Junior Django Developer")
        applicant.status = 2
        applicant.save()
        self.run_command()
        applicant.refresh_from_db()
        self.assertEqual(applicant.status, 2)

    def test_django_job_shows_a_spread_of_skill_match_scores(self):
        self.run_command()
        job = Job.objects.get(title="Junior Django Developer")
        required = [tag.name for tag in job.tags.all()]
        self.assertEqual(sorted(required), ["django", "git", "python", "sql"])
        scores = {
            applicant.user.email.split("@")[0]: skill_match(required, applicant.user.skills.split(","))[0]
            for applicant in job.applicants.select_related("user")
        }
        self.assertEqual(scores, {"rahim": 100, "nusrat": 75, "sultana": 50, "tanvir": 25, "karim": 0})

    def test_seeding_sends_no_email(self):
        self.run_command()
        self.run_command()
        self.assertEqual(len(mail.outbox), 0)
