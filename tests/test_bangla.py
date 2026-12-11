import re

from django.test import TestCase
from django.urls import reverse
from django.utils import translation

BANGLA_RE = re.compile("[\u0980-\u09ff]")


def has_bangla(html):
    return bool(BANGLA_RE.search(html.decode("utf-8", "ignore") if isinstance(html, bytes) else html))


class BanglaLabelTests(TestCase):
    def test_english_is_the_default(self):
        response = self.client.get("/en/login/")
        self.assertContains(response, "Sign in")
        self.assertContains(response, "Companies")

    def test_bangla_login_page_and_navigation(self):
        response = self.client.get("/bn/login/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "সাইন ইন")
        self.assertContains(response, "কোম্পানি")
        self.assertContains(response, 'lang="bn"')

    def test_bangla_home_page_renders(self):
        response = self.client.get("/bn/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "চাকরি")

    def test_language_menu_lists_both_languages(self):
        response = self.client.get("/en/")
        self.assertContains(response, "বাংলা")
        self.assertContains(response, 'href="/bn/"')

    def test_bangla_renders_on_public_pages(self):
        for path in (
            "/bn/",
            "/bn/jobs/",
            "/bn/search/",
            "/bn/companies/",
            "/bn/companies/featured/",
            "/bn/about-us/",
            "/bn/faq/",
            "/bn/contact/",
            "/bn/login/",
            "/bn/employee/register/",
            "/bn/employer/register/",
            "/bn/employee/templates",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(has_bangla(response.content), f"no Bangla text on {path}")

    def test_translation_catalogue_is_compiled(self):
        with translation.override("bn"):
            self.assertEqual(translation.gettext("Logout"), "লগআউট")
            self.assertEqual(translation.gettext("Password"), "পাসওয়ার্ড")
            self.assertEqual(translation.gettext("Register as candidate"), "প্রার্থী হিসেবে নিবন্ধন করুন")
            self.assertEqual(translation.gettext("For job seekers"), "চাকরিপ্রার্থীদের জন্য")
            self.assertEqual(translation.gettext("Application deadline"), "আবেদনের শেষ তারিখ")
