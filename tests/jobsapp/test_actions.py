from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from jobsapp.models import Favorite
from tests.factories.job_factory import CompanyFactory, JobFactory


class FavoriteTests(TestCase):
    def setUp(self):
        self.job = JobFactory()
        self.user = User.objects.create_user(email="seeker@example.com", password="password", role="employee")
        self.url = reverse("jobs:favorite")

    def test_get_is_not_allowed(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.url, {"job_id": self.job.id}).status_code, 405)

    def test_anonymous_post_is_rejected(self):
        response = self.client.post(self.url, {"job_id": self.job.id})
        self.assertEqual(response.status_code, 401)
        self.assertFalse(Favorite.objects.exists())

    def test_toggle_adds_removes_and_adds_again(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(self.url, {"job_id": self.job.id}).json()["status"], "added")
        self.assertFalse(Favorite.objects.get(user=self.user, job=self.job).soft_deleted)
        self.assertEqual(self.client.post(self.url, {"job_id": self.job.id}).json()["status"], "removed")
        self.assertTrue(Favorite.objects.get(user=self.user, job=self.job).soft_deleted)
        self.assertEqual(self.client.post(self.url, {"job_id": self.job.id}).json()["status"], "added")
        self.assertEqual(Favorite.objects.filter(user=self.user, job=self.job).count(), 1)
        self.assertFalse(Favorite.objects.get(user=self.user, job=self.job).soft_deleted)

    def test_unknown_job_is_a_404(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(self.url, {"job_id": 999999}).status_code, 404)

    def test_missing_job_id_is_a_400(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(self.url, {}).status_code, 400)


class MarkFilledTests(TestCase):
    def setUp(self):
        self.employer = User.objects.create_user(email="boss@example.com", password="password", role="employer")
        self.job = JobFactory(company=CompanyFactory(user=self.employer))
        self.url = reverse("jobs:job-mark-filled", args=[self.job.id])

    def test_get_is_not_allowed(self):
        self.client.force_login(self.employer)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.job.refresh_from_db()
        self.assertFalse(self.job.filled)

    def test_employer_marks_own_job_as_filled(self):
        self.client.force_login(self.employer)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 302)
        self.job.refresh_from_db()
        self.assertTrue(self.job.filled)

    def test_another_employer_cannot_mark_it(self):
        other = User.objects.create_user(email="rival@example.com", password="password", role="employer")
        self.client.force_login(other)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.job.refresh_from_db()
        self.assertFalse(self.job.filled)

    def test_job_seeker_cannot_mark_it(self):
        seeker = User.objects.create_user(email="seeker@example.com", password="password", role="employee")
        self.client.force_login(seeker)
        self.assertEqual(self.client.post(self.url).status_code, 403)
        self.job.refresh_from_db()
        self.assertFalse(self.job.filled)
