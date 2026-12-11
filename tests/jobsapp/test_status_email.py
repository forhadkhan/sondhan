from django.core import mail
from django.test import TestCase
from django.urls import reverse

from jobsapp.models import Applicant
from tests.jobsapp.helpers import PASSWORD, apply, make_employee, make_employer, make_job


class StatusEmailTests(TestCase):
    def setUp(self):
        self.employer = make_employer()
        self.job = make_job(self.employer)
        self.seeker = make_employee("seeker@example.com")
        self.applicant = apply(self.seeker, self.job)
        self.url = reverse("jobs:applicant-send-response", args=[self.applicant.id])
        self.client.login(email=self.employer.email, password=PASSWORD)

    def test_status_change_sends_one_email_to_applicant(self):
        response = self.client.post(self.url, {"status": "2", "comment": "Welcome aboard"})
        self.assertEqual(response.status_code, 302)
        self.applicant.refresh_from_db()
        self.assertEqual(self.applicant.status, 2)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ["seeker@example.com"])
        self.assertIn("Accepted", message.subject)
        self.assertIn(self.job.title, message.body)
        self.assertIn("Welcome aboard", message.body)

    def test_same_status_with_comment_sends_message_email(self):
        # A comment-only response is a message to the candidate, so it emails.
        self.client.post(self.url, {"status": "1", "comment": "still thinking"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("still thinking", mail.outbox[0].body)

    def test_rejection_email(self):
        self.client.post(self.url, {"status": "3", "comment": ""})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Rejected", mail.outbox[0].subject)

    def test_invalid_status_is_refused(self):
        self.client.post(self.url, {"status": "9", "comment": ""})
        self.applicant.refresh_from_db()
        self.assertEqual(self.applicant.status, 1)
        self.assertEqual(len(mail.outbox), 0)

    def test_other_employer_cannot_change_status(self):
        other = make_employer("other@example.com")
        self.client.logout()
        self.client.login(email=other.email, password=PASSWORD)
        response = self.client.post(self.url, {"status": "2", "comment": ""})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(Applicant.objects.get(pk=self.applicant.pk).status, 1)
        self.assertEqual(len(mail.outbox), 0)

    def test_employee_cannot_change_status(self):
        self.client.logout()
        self.client.login(email=self.seeker.email, password=PASSWORD)
        response = self.client.post(self.url, {"status": "2", "comment": ""})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(len(mail.outbox), 0)
