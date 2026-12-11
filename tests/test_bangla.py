from django.test import TestCase
from django.urls import reverse
from django.utils import translation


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

    def test_translation_catalogue_is_compiled(self):
        with translation.override("bn"):
            self.assertEqual(translation.gettext("Logout"), "লগআউট")
