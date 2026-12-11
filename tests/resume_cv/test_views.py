import json
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from resume_cv.models import ResumeCv, ResumeCvTemplate


class ResumeTemplateSeedTests(TestCase):
    def run_seed(self):
        call_command("seed_resume_templates", stdout=StringIO())

    def test_seed_creates_active_templates_with_previews(self):
        self.run_seed()
        templates = ResumeCvTemplate.objects.filter(active=True)
        self.assertEqual(templates.count(), 3)
        for template in templates:
            self.assertIn("resumecv-layout", template.content)
            self.assertTrue(template.style)
            self.assertTrue(template.thumbnail)

    def test_running_the_seed_twice_creates_no_duplicates(self):
        self.run_seed()
        before = ResumeCvTemplate.objects.count()
        self.run_seed()
        self.assertEqual(ResumeCvTemplate.objects.count(), before)

    def test_templates_page_lists_the_seeded_templates(self):
        self.run_seed()
        response = self.client.get(reverse("jobs:employee-resume-templates"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Emerald classic")
        self.assertContains(response, "Saffron sidebar")
        self.assertContains(response, "Minimal ink")


class ResumeBuilderTests(TestCase):
    def setUp(self):
        self.run_seed()
        self.owner = User.objects.create_user(email="owner@example.com", password="password", role="employee")
        self.other = User.objects.create_user(email="other@example.com", password="password", role="employee")
        self.resume = ResumeCv.objects.create(
            user=self.owner, template=ResumeCvTemplate.objects.first(), name="My resume"
        )
        self.builder_url = reverse("jobs:employee-resume-builder", kwargs={"code": self.resume.code})
        self.update_url = reverse("jobs:employee-resume-update-builder", args=[self.resume.id])
        self.load_url = reverse("jobs:employee-resume-load-builder", args=[self.resume.id])

    def run_seed(self):
        call_command("seed_resume_templates", stdout=StringIO())

    def test_builder_requires_login(self):
        response = self.client.get(self.builder_url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_owner_can_open_the_builder(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.builder_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "My resume")

    def test_another_user_cannot_open_the_builder(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.builder_url).status_code, 404)

    def test_update_requires_login_and_post(self):
        self.assertEqual(self.client.post(self.update_url, "{}", content_type="application/json").status_code, 302)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.update_url).status_code, 405)

    def test_owner_can_save_the_canvas(self):
        self.client.force_login(self.owner)
        body = json.dumps({"gjs-html": "<p>Saved</p>", "gjs-css": "#resumecv-layout { color: red; }"})
        response = self.client.post(self.update_url, body, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["success"], "Updated successfully")
        self.resume.refresh_from_db()
        self.assertEqual(self.resume.content, "<p>Saved</p>")
        self.assertEqual(self.resume.style, "#resumecv-layout { color: red; }")

    def test_another_user_cannot_save_the_canvas(self):
        self.client.force_login(self.other)
        body = json.dumps({"gjs-html": "<p>Hijacked</p>"})
        self.assertEqual(self.client.post(self.update_url, body, content_type="application/json").status_code, 404)
        self.resume.refresh_from_db()
        self.assertIsNone(self.resume.content)

    def test_invalid_json_is_rejected(self):
        self.client.force_login(self.owner)
        response = self.client.post(self.update_url, "not json", content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_load_returns_the_saved_canvas_or_the_template(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.load_url)
        self.assertEqual(response.json()["gjs-html"], self.resume.template.content)
        self.resume.content = "<p>Mine</p>"
        self.resume.save()
        self.assertEqual(self.client.get(self.load_url).json()["gjs-html"], "<p>Mine</p>")

    def test_another_user_cannot_load_the_canvas(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.load_url).status_code, 404)

    def test_change_template_returns_content_and_requires_login(self):
        template = ResumeCvTemplate.objects.last()
        url = reverse("jobs:employee-resume-load-template", args=[template.id])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.owner)
        response = self.client.get(url)
        self.assertEqual(response.json()["content"], template.content)


class ResumePdfTests(TestCase):
    def setUp(self):
        call_command("seed_resume_templates", stdout=StringIO())
        self.user = User.objects.create_user(email="pdf@example.com", password="password", role="employee")
        self.resume = ResumeCv.objects.create(
            user=self.user, template=ResumeCvTemplate.objects.first(), name="CV for the board"
        )

    def test_owner_downloads_a_pdf(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("jobs:employee-resume-pdf", args=[self.resume.id]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn('filename="CV for the board.pdf"', response["Content-Disposition"])
        self.assertTrue(response.content.startswith(b"%PDF-1.4"))
        self.assertTrue(response.content.rstrip().endswith(b"%%EOF"))

    def test_pdf_needs_login_and_ownership(self):
        self.assertEqual(
            self.client.get(reverse("jobs:employee-resume-pdf", args=[self.resume.id])).status_code, 302
        )
        other = User.objects.create_user(email="other@example.com", password="password", role="employee")
        self.client.force_login(other)
        self.assertEqual(
            self.client.get(reverse("jobs:employee-resume-pdf", args=[self.resume.id])).status_code, 404
        )
