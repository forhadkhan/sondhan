import re

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from accounts.models import User

OLD_PASSWORD = "Abcdefgh.1"
NEW_PASSWORD = "NewPass2026x"


class PasswordResetTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="reset@example.com", password=OLD_PASSWORD, first_name="Reset", last_name="User"
        )

    def _request_reset(self, email="reset@example.com"):
        return self.client.post(reverse("accounts:password-reset"), {"email": email})

    def test_reset_form_page(self):
        response = self.client.get(reverse("accounts:password-reset"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/password_reset_form.html")

    def test_reset_sends_email_with_link_and_html(self):
        response = self._request_reset()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ["reset@example.com"])
        self.assertIn("Reset your password", message.subject)
        self.assertIn("/password-reset/confirm/", message.body)
        self.assertEqual(len(message.alternatives), 1)
        self.assertEqual(message.alternatives[0][1], "text/html")
        self.assertIn("Reset your password", message.alternatives[0][0])

    def test_reset_unknown_email_sends_nothing_but_redirects(self):
        response = self._request_reset("nobody@example.com")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 0)

    def test_full_reset_flow_changes_password_and_sends_confirmation(self):
        self._request_reset()
        match = re.search(r"(/[^<\s]+/password-reset/confirm/[^/\s]+/[^/\s]+/)", mail.outbox[0].body)
        self.assertIsNotNone(match)
        confirm_url = match.group(1)
        response = self.client.get(confirm_url)
        self.assertEqual(response.status_code, 302)  # token moved into the session
        form_url = response.url
        response = self.client.post(
            form_url, {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD}
        )
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))
        self.assertEqual(len(mail.outbox), 2)
        confirmation = mail.outbox[1]
        self.assertIn("password was changed", confirmation.subject)
        self.assertIn("just changed", confirmation.body)

    def test_invalid_token_shows_unsuccessful_page(self):
        uidb64 = "MQ"  # user 1
        url = reverse("accounts:password-reset-confirm", kwargs={"uidb64": uidb64, "token": "bad-token"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "not valid")
        self.assertEqual(len(mail.outbox), 0)


class PasswordChangeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="change@example.com", password=OLD_PASSWORD, first_name="Change", last_name="User"
        )
        self.client.login(email="change@example.com", password=OLD_PASSWORD)

    def test_change_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("accounts:password-change"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_change_form_page(self):
        response = self.client.get(reverse("accounts:password-change"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/password_change_form.html")

    def test_wrong_current_password_sends_nothing(self):
        response = self.client.post(
            reverse("accounts:password-change"),
            {
                "old_password": "WrongPass2026x",
                "new_password1": NEW_PASSWORD,
                "new_password2": NEW_PASSWORD,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.user.check_password(OLD_PASSWORD))
        self.assertEqual(len(mail.outbox), 0)

    def test_change_sends_confirmation_email(self):
        response = self.client.post(
            reverse("accounts:password-change"),
            {
                "old_password": OLD_PASSWORD,
                "new_password1": NEW_PASSWORD,
                "new_password2": NEW_PASSWORD,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertURLEqual(response.url, reverse("accounts:password-change-done"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))
        self.assertEqual(len(mail.outbox), 1)
        confirmation = mail.outbox[0]
        self.assertEqual(confirmation.to, ["change@example.com"])
        self.assertIn("password was changed", confirmation.subject)
        self.assertIn("Account email", confirmation.body)
        self.assertEqual(len(confirmation.alternatives), 1)
        self.assertEqual(confirmation.alternatives[0][1], "text/html")
