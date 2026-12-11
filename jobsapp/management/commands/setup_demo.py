from datetime import timedelta
from decimal import Decimal

from django.conf import settings as dj_settings
from django.contrib.sites.models import Site
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from categories.models import Category
from jobsapp.models import Applicant, Company, Job
from tags.models import Tag

DEMO_PASSWORD = "password"  # local demo accounts only; never use on a site reachable from the internet

PENDING, ACCEPTED, REJECTED = 1, 2, 3

# email, first name, last name, skills (the skill-match score compares these with the job's tags)
SEEKERS = [
    ("rahim@example.com", "Rahim", "Uddin", "python, django, sql, git"),
    ("sultana@example.com", "Sultana", "Akter", "python, sql"),
    ("karim@example.com", "Karim", "Hossain", "html, css, javascript"),
    ("nusrat@example.com", "Nusrat", "Jahan", "python, django, sql, html"),
    ("tanvir@example.com", "Tanvir", "Ahmed", "python, javascript, css"),
    ("mitu@example.com", "Mitu", "Rahman", "figma, ui design, prototyping, css"),
    ("arif@example.com", "Arif", "Chowdhury", "sql, excel, python, power bi"),
    ("farzana@example.com", "Farzana", "Islam", "seo, content writing, social media, canva"),
]

CATEGORIES = {
    "Software Engineering": "Building and maintaining web and software products.",
    "Design": "Interface, product and brand design.",
    "Data & Analytics": "Turning business data into reports and decisions.",
    "Marketing": "Growing an audience and bringing in customers.",
}

# "tags" are the required skills; "applicants" maps a seeker email to the status of the application
JOBS = [
    {
        "title": "Junior Django Developer",
        "category": "Software Engineering",
        "tags": ["python", "django", "sql", "git"],
        "description": "Join our small product team and help build the booking and invoicing tools our clients use every day. "
        "You will work with two senior developers who review your code and help you grow.",
        "responsibilities": "Build and fix features in a Django application.\nWrite SQL queries and database migrations.\n"
        "Write tests for the code you add.\nTake part in code reviews.",
        "requirements": "Good knowledge of Python and basic Django.\nComfortable with SQL and Git.\n"
        "A degree in computer science or a similar field, or equal practical experience.",
        "workplace": "hybrid",
        "level": "entry",
        "type": "1",
        "salary": (35000, 50000),
        "applicants": {
            "rahim@example.com": PENDING,
            "nusrat@example.com": PENDING,
            "sultana@example.com": PENDING,
            "tanvir@example.com": PENDING,
            "karim@example.com": PENDING,
        },
    },
    {
        "title": "Frontend Developer",
        "category": "Software Engineering",
        "tags": ["html", "css", "javascript"],
        "description": "Turn designs into fast, accessible web pages for our customer portal. You will work closely with the "
        "designer and the backend team.",
        "responsibilities": "Build responsive pages with HTML, CSS and JavaScript.\nFix browser and layout bugs.\n"
        "Keep pages accessible and quick to load.",
        "requirements": "Solid HTML, CSS and JavaScript.\nExperience with a CSS framework such as Bootstrap.\n"
        "A small portfolio or GitHub projects.",
        "workplace": "on_site",
        "level": "entry",
        "type": "1",
        "salary": (30000, 45000),
        "applicants": {
            "karim@example.com": ACCEPTED,
            "tanvir@example.com": PENDING,
            "mitu@example.com": PENDING,
            "rahim@example.com": REJECTED,
        },
    },
    {
        "title": "UI/UX Designer",
        "category": "Design",
        "tags": ["figma", "ui design", "prototyping"],
        "description": "Design clear, friendly screens for our web and mobile products, from the first sketch to the final "
        "hand-off to developers.",
        "responsibilities": "Create wireframes and clickable prototypes in Figma.\nRun short usability tests with real users.\n"
        "Keep a shared design system up to date.",
        "requirements": "A portfolio with at least three projects.\nGood knowledge of Figma.\nA basic understanding of HTML and CSS.",
        "workplace": "hybrid",
        "level": "mid",
        "type": "1",
        "salary": (40000, 60000),
        "applicants": {
            "mitu@example.com": ACCEPTED,
            "karim@example.com": PENDING,
            "farzana@example.com": REJECTED,
        },
    },
    {
        "title": "Data Analyst",
        "category": "Data & Analytics",
        "tags": ["sql", "excel", "python", "power bi"],
        "description": "Help our operations team understand sales and delivery numbers. You will build weekly reports and "
        "dashboards and answer questions with data.",
        "responsibilities": "Write SQL queries to pull and clean data.\nBuild dashboards in Power BI.\n"
        "Summarise findings for non-technical colleagues.",
        "requirements": "Strong SQL and Excel.\nBasic Python for analysis.\nClear written and spoken communication.",
        "workplace": "on_site",
        "level": "entry",
        "type": "1",
        "salary": (35000, 55000),
        "applicants": {
            "arif@example.com": ACCEPTED,
            "sultana@example.com": PENDING,
            "rahim@example.com": PENDING,
            "nusrat@example.com": PENDING,
        },
    },
    {
        "title": "Digital Marketing Executive",
        "category": "Marketing",
        "tags": ["seo", "social media", "content writing", "canva"],
        "description": "Plan and run our social media and search campaigns, and write the posts and articles that go with them.",
        "responsibilities": "Publish and schedule social media posts.\nWrite blog articles with basic SEO in mind.\n"
        "Report monthly on visits and sign-ups.",
        "requirements": "Good written English and Bangla.\nKnowledge of SEO basics.\nAble to make simple graphics in Canva.",
        "workplace": "remote",
        "level": "entry",
        "type": "2",
        "salary": (20000, 30000),
        "applicants": {
            "farzana@example.com": ACCEPTED,
            "mitu@example.com": PENDING,
            "sultana@example.com": REJECTED,
        },
    },
]


class Command(BaseCommand):
    help = (
        "Create local demo accounts, one company, five jobs in four categories, eight job seekers and 19 sample "
        "applications. Safe to run twice. Sends no emails."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        domain = (dj_settings.SITE_URL or "sondhan.test").split("://")[-1].strip("/")
        Site.objects.update_or_create(id=1, defaults={"domain": domain, "name": "Sondhan"})
        admin = self._user("admin@example.com", "Admin", "User", "employer", is_staff=True, is_superuser=True)
        employer = self._user("employer@example.com", "Demo", "Employer", "employer")
        seekers = {
            email: self._user(email, first, last, "employee", skills=skills) for email, first, last, skills in SEEKERS
        }

        categories = {
            name: Category.objects.get_or_create(name=name, defaults={"description": text})[0]
            for name, text in CATEGORIES.items()
        }
        company, _ = Company.objects.get_or_create(
            user=employer,
            name="Demo Tech Ltd",
            defaults={
                "tagline": "Software for small businesses in Bangladesh",
                "description": "Demo Tech Ltd builds booking, invoicing and reporting tools for small shops and clinics. "
                "This is sample data for a project demo.",
                "industry": "Software",
                "headquarters": "Dhaka",
                "size": "2",
            },
        )

        applications = 0
        for spec in JOBS:
            job, _ = Job.objects.get_or_create(
                user=employer,
                company=company,
                title=spec["title"],
                defaults={
                    "category": categories[spec["category"]],
                    "description": spec["description"],
                    "responsibilities": spec["responsibilities"],
                    "requirements": spec["requirements"],
                    "location": "Dhaka",
                    "type": spec["type"],
                    "workplace_type": spec["workplace"],
                    "experience_level": spec["level"],
                    "salary_min": Decimal(spec["salary"][0]),
                    "salary_max": Decimal(spec["salary"][1]),
                    "application_deadline": timezone.now() + timedelta(days=60),
                },
            )
            job.tags.set([Tag.objects.get_or_create(name=name)[0] for name in spec["tags"]])
            for email, status in spec["applicants"].items():
                # The status is used only when the application is first created, so running the command again never
                # undoes an accept or reject made during a demo. Created through the ORM, so no email is sent.
                Applicant.objects.get_or_create(user=seekers[email], job=job, defaults={"status": status})
                applications += 1

        # The resume builder is a dead end without at least one active template.
        call_command("seed_resume_templates", stdout=self.stdout)

        self.stdout.write(
            self.style.SUCCESS(f"Demo data ready: {len(JOBS)} jobs, {len(seekers)} job seekers, {applications} applications.")
        )
        self.stdout.write("Local demo logins (email / password), password is 'password' for all:")
        for user in [admin, employer, *seekers.values()]:
            self.stdout.write(f"  {user.email} ({user.role})")

    def _user(self, email, first, last, role, **extra):
        user, created = User.objects.get_or_create(
            email=email, defaults={"first_name": first, "last_name": last, "role": role, **extra}
        )
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save()
        return user
