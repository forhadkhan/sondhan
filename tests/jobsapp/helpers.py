"""Small builders shared by the contribution tests."""
from accounts.models import User
from jobsapp.models import Applicant
from tags.models import Tag
from tests.factories.job_factory import CompanyFactory, JobFactory

PASSWORD = "Str0ng-Pass-9"


def make_employer(email="employer@example.com"):
    return User.objects.create_user(email=email, password=PASSWORD, role="employer", first_name="Acme", last_name="Ltd")


def make_employee(email="seeker@example.com", skills="", first_name="Sam", last_name="Seeker"):
    return User.objects.create_user(
        email=email, password=PASSWORD, role="employee", skills=skills, first_name=first_name, last_name=last_name
    )


def make_job(employer, skills=("python", "django", "sql", "git")):
    company = CompanyFactory(user=employer)
    job = JobFactory(company=company, user=employer)
    for name in skills:
        job.tags.add(Tag.objects.get_or_create(name=name)[0])
    return job


def apply(user, job, status=1):
    return Applicant.objects.create(user=user, job=job, status=status)
