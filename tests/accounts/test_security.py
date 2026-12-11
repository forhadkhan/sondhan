from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.forms import MAX_PASSWORD_LENGTH, EmployeeRegistrationForm
from accounts.models import User

GOOD = "Str0ng-Pass-9"


def registration_data(**changes):
    data = {
        "first_name": "Sam",
        "last_name": "Seeker",
        "email": "sam@example.com",
        "gender": "male",
        "password1": GOOD,
        "password2": GOOD,
    }
    data.update(changes)
    return data


class PasswordValidatorTests(TestCase):
    def test_all_four_validators_are_enabled(self):
        from django.conf import settings

        names = [v["NAME"].rsplit(".", 1)[1] for v in settings.AUTH_PASSWORD_VALIDATORS]
        self.assertEqual(
            names,
            [
                "UserAttributeSimilarityValidator",
                "MinimumLengthValidator",
                "CommonPasswordValidator",
                "NumericPasswordValidator",
            ],
        )

    def test_weak_passwords_are_rejected(self):
        for weak in ["short1", "password123", "12345678901", "qwertyuiop"]:
            with self.assertRaises(ValidationError, msg=weak):
                validate_password(weak)

    def test_strong_password_is_accepted(self):
        validate_password(GOOD)


class RegistrationTests(TestCase):
    url = "accounts:employee-register"

    def test_valid_registration_creates_employee_with_hashed_password(self):
        response = self.client.post(reverse(self.url), registration_data())
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email="sam@example.com")
        self.assertEqual(user.role, "employee")
        self.assertNotEqual(user.password, GOOD)
        self.assertTrue(user.check_password(GOOD))

    def test_weak_password_is_not_registered(self):
        for weak in ["abc12", "12345678", "password"]:
            response = self.client.post(reverse(self.url), registration_data(password1=weak, password2=weak))
            self.assertEqual(response.status_code, 200, weak)
        self.assertFalse(User.objects.filter(email="sam@example.com").exists())

    def test_password_similar_to_email_is_rejected(self):
        data = registration_data(email="jonathan@example.com", password1="jonathan1", password2="jonathan1")
        self.assertEqual(self.client.post(reverse(self.url), data).status_code, 200)
        self.assertFalse(User.objects.filter(email="jonathan@example.com").exists())

    def test_empty_fields_are_rejected(self):
        for field in ["first_name", "last_name", "email", "gender", "password1"]:
            response = self.client.post(reverse(self.url), registration_data(**{field: ""}))
            self.assertEqual(response.status_code, 200, field)
        self.assertEqual(User.objects.count(), 0)

    def test_mismatched_passwords_are_rejected(self):
        response = self.client.post(reverse(self.url), registration_data(password2="Different-Pass-1"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 0)

    def test_oversized_input_is_rejected(self):
        form = EmployeeRegistrationForm(registration_data(first_name="a" * 200))
        self.assertIn("first_name", form.errors)
        form = EmployeeRegistrationForm(registration_data(email="a" * 250 + "@example.com"))
        self.assertIn("email", form.errors)
        long_pw = "Aa1-" * (MAX_PASSWORD_LENGTH // 4 + 5)
        form = EmployeeRegistrationForm(registration_data(password1=long_pw, password2=long_pw))
        self.assertIn("password1", form.errors)

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(email="sam@example.com", password=GOOD, role="employee")
        response = self.client.post(reverse(self.url), registration_data())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 1)

    def test_employer_registration_validates_password(self):
        data = {"first_name": "Acme", "last_name": "Dhaka", "email": "hr@acme.com", "password1": "12345678", "password2": "12345678"}
        self.assertEqual(self.client.post(reverse("accounts:employer-register"), data).status_code, 200)
        self.assertFalse(User.objects.filter(email="hr@acme.com").exists())
        data.update(password1=GOOD, password2=GOOD)
        self.assertEqual(self.client.post(reverse("accounts:employer-register"), data).status_code, 302)
        self.assertEqual(User.objects.get(email="hr@acme.com").role, "employer")


class LoginTests(TestCase):
    def setUp(self):
        User.objects.create_user(email="sam@example.com", password=GOOD, role="employee")
        self.url = reverse("accounts:login")

    def test_login_with_right_password(self):
        response = self.client.post(self.url, {"email": "sam@example.com", "password": GOOD})
        self.assertEqual(response.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)

    def test_wrong_password_and_unknown_user_fail(self):
        for email, password in [("sam@example.com", "wrong-password"), ("nobody@example.com", GOOD)]:
            response = self.client.post(self.url, {"email": email, "password": password})
            self.assertEqual(response.status_code, 200)
            self.assertNotIn("_auth_user_id", self.client.session)

    def test_empty_fields_fail(self):
        for data in [{"email": "", "password": GOOD}, {"email": "sam@example.com", "password": ""}, {}]:
            self.assertEqual(self.client.post(self.url, data).status_code, 200)
            self.assertNotIn("_auth_user_id", self.client.session)

    def test_oversized_password_is_rejected_before_hashing(self):
        response = self.client.post(self.url, {"email": "sam@example.com", "password": "x" * 5000})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_inactive_user_cannot_log_in(self):
        User.objects.filter(email="sam@example.com").update(is_active=False)
        response = self.client.post(self.url, {"email": "sam@example.com", "password": GOOD})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_next_on_same_site_is_followed(self):
        response = self.client.post(self.url + "?next=/en/jobs/", {"email": "sam@example.com", "password": GOOD})
        self.assertEqual(response.url, "/en/jobs/")

    def test_next_to_other_site_is_ignored(self):
        for bad in ["https://evil.example/phish", "//evil.example/phish"]:
            self.client.logout()
            response = self.client.post(self.url + "?next=" + bad, {"email": "sam@example.com", "password": GOOD})
            self.assertEqual(response.url, "/", bad)
