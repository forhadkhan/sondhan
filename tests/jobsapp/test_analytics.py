from django.test import TestCase
from django.urls import reverse

from tests.jobsapp.helpers import PASSWORD, apply, make_employee, make_employer, make_job


class AnalyticsViewTests(TestCase):
    def setUp(self):
        self.employer = make_employer()
        self.job_a = make_job(self.employer)
        self.job_b = make_job(self.employer)
        for i, status in enumerate([1, 1, 2, 3]):
            apply(make_employee(f"a{i}@example.com"), self.job_a, status=status)
        apply(make_employee("b0@example.com"), self.job_b, status=2)
        # another employer's data must not leak in
        other = make_employer("other@example.com")
        apply(make_employee("x@example.com"), make_job(other), status=1)
        self.url = reverse("jobs:employer-analytics")

    def test_counts_per_job_and_totals(self):
        self.client.login(email=self.employer.email, password=PASSWORD)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        rows = {job.id: (job.total, job.pending, job.accepted, job.rejected) for job in response.context["jobs"]}
        self.assertEqual(rows[self.job_a.id], (4, 2, 1, 1))
        self.assertEqual(rows[self.job_b.id], (1, 0, 1, 0))
        self.assertEqual(response.context["totals"], {"jobs": 2, "total": 5, "pending": 2, "accepted": 2, "rejected": 1, "shortlisted": 0, "interview": 0, "offer": 0, "hired": 0, "withdrawn": 0})

    def test_most_applied_job_first(self):
        self.client.login(email=self.employer.email, password=PASSWORD)
        jobs = self.client.get(self.url).context["jobs"]
        self.assertEqual(jobs[0].id, self.job_a.id)

    def test_employee_is_forbidden_and_anonymous_redirected(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)
        seeker = make_employee("s@example.com")
        self.client.login(email=seeker.email, password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_employer_without_jobs(self):
        empty = make_employer("empty@example.com")
        self.client.login(email=empty.email, password=PASSWORD)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "not posted any jobs")
