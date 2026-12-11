from io import StringIO

from django.core.management import call_command
from django.test import TestCase

REMOVED_CLAIMS = ["Millions of jobs", "Google Play", "App Store", "#1 Job Platform", "Platform in Bangladesh", "Search App"]


class HomePageTests(TestCase):
    def test_home_renders_in_both_languages_without_the_removed_claims(self):
        call_command("setup_demo", stdout=StringIO())
        for language in ["en", "bn"]:
            response = self.client.get(f"/{language}/")
            self.assertEqual(response.status_code, 200, language)
            for claim in REMOVED_CLAIMS:
                self.assertNotContains(response, claim)

    def test_home_shows_the_real_counts_and_real_categories(self):
        call_command("setup_demo", stdout=StringIO())
        response = self.client.get("/en/")
        self.assertEqual(response.context["live_jobs_count"], 5)
        self.assertEqual(response.context["companies_count"], 1)
        self.assertEqual(response.context["candidates_count"], 8)
        self.assertContains(response, "Find a job that matches")
        self.assertContains(response, "Software Engineering")
        self.assertNotContains(response, "Finance")

    def test_bangla_home_hero_is_translated(self):
        response = self.client.get("/bn/")
        self.assertContains(response, "আপনার দক্ষতার সাথে মানানসই চাকরি")
        self.assertContains(response, "চাকরি খুঁজুন")
        self.assertNotContains(response, "Find a job that matches")

    def test_home_renders_with_an_empty_database(self):
        response = self.client.get("/en/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No jobs available right now.")
