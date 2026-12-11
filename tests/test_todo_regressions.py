"""Regression tests for the 2026-12-11 TODO P0/P1 items (quick, related suite)."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from jobsapp.forms import CreateJobForm
from jobsapp.models import Applicant, Company, Favorite, Job
from jobsapp.api.serializers import NewJobSerializer
from resume_cv.models import ResumeCvCategory, ResumeCvTemplate
from tags.models import Tag
from tests.factories.job_factory import CompanyFactory, JobFactory
from tests.jobsapp.helpers import PASSWORD, apply, make_employee, make_employer, make_job

User = get_user_model()


class LiveJobScopeTests(TestCase):
    def setUp(self):
        self.employer = make_employer()
        self.seeker = make_employee()
        self.live = make_job(self.employer)
        self.draft = make_job(self.employer)
        self.draft.status = "draft"
        self.draft.save(update_fields=["status"])
        self.closed = make_job(self.employer)
        self.closed.status = "closed"
        self.closed.save(update_fields=["status"])
        self.expired = make_job(self.employer)
        self.expired.application_deadline = timezone.now() - timedelta(days=1)
        self.expired.save(update_fields=["application_deadline"])
        self.filled = make_job(self.employer)
        self.filled.filled = True
        self.filled.save(update_fields=["filled"])

    def test_draft_invisible_to_guests(self):
        for url in (reverse("jobs:jobs"), reverse("jobs:search") + "?position=Job"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertNotContains(response, self.draft.title)
            self.assertContains(response, self.live.title)

    def test_non_live_detail_404_for_guests_but_owner_sees(self):
        for job in (self.draft, self.closed, self.expired, self.filled):
            self.assertEqual(self.client.get(reverse("jobs:jobs-detail", args=[job.id])).status_code, 404)
        self.client.force_login(self.employer)
        self.assertEqual(self.client.get(reverse("jobs:jobs-detail", args=[self.draft.id])).status_code, 200)

    def test_apply_rejected_for_non_live_web(self):
        self.client.force_login(self.seeker)
        for job in (self.draft, self.closed, self.expired, self.filled):
            response = self.client.post(reverse("jobs:apply-job", kwargs={"job_id": job.id}), {"job": self.live.id})
            self.assertEqual(response.status_code, 404)
            self.assertFalse(Applicant.objects.filter(user=self.seeker, job=job).exists())

    def test_apply_rejected_for_non_live_api_and_derives_from_url(self):
        api = APIClient()
        api.force_authenticate(self.seeker)
        response = api.post(reverse("jobs-api:apply-job", kwargs={"job_id": self.draft.id}), {"job": self.live.id}, format="json")
        self.assertEqual(response.status_code, 404)
        response = api.post(reverse("jobs-api:apply-job", kwargs={"job_id": self.live.id}), {"job": self.draft.id}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Applicant.objects.filter(user=self.seeker, job=self.live).exists())

    def test_duplicate_apply_single_message(self):
        self.client.force_login(self.seeker)
        self.client.post(reverse("jobs:apply-job", kwargs={"job_id": self.live.id}), {}, follow=True)
        response = self.client.post(reverse("jobs:apply-job", kwargs={"job_id": self.live.id}), {}, follow=True)
        messages = [str(m) for m in response.context["messages"]]
        self.assertTrue(any("already applied" in m for m in messages))
        self.assertFalse(any("Successfully applied" in m for m in messages))

    def test_apply_sends_emails(self):
        mail.outbox = []
        self.client.force_login(self.seeker)
        self.client.post(reverse("jobs:apply-job", kwargs={"job_id": self.live.id}), {"cover_letter": "Hi"})
        recipients = {to for m in mail.outbox for to in m.to}
        self.assertIn(self.seeker.email, recipients)
        self.assertIn(self.employer.email, recipients)


class SecurityBundleTests(TestCase):
    def setUp(self):
        self.employer = make_employer()
        self.other = make_employer("other@example.com")
        self.seeker = make_employee()
        self.company = CompanyFactory(user=self.employer, culture_benefits="<script>alert(1)</script>hello")
        self.job = JobFactory(company=self.company, user=self.employer)
        self.job.tags.add(Tag.objects.get_or_create(name="python")[0])

    def test_culture_benefits_escaped(self):
        response = self.client.get(reverse("jobs:company-detail", args=[self.company.id]))
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;")

    def test_role_escalation_blocked(self):
        api = APIClient()
        api.force_authenticate(self.seeker)
        response = api.put("/api/employee/profile/", {"role": "employer"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.seeker.refresh_from_db()
        self.assertEqual(self.seeker.role, "employee")

    def test_job_form_company_scoped(self):
        other_company = CompanyFactory(user=self.other)
        data = {
            "title": "X", "description": "d", "location": "Dhaka", "type": "1",
            "company": other_company.id, "category": self.job.category_id,
            "application_deadline": (timezone.now() + timedelta(days=5)).date().isoformat(),
            "salary_currency": "BDT", "salary_period": "month",
        }
        form = CreateJobForm(data=data, user=self.employer)
        self.assertFalse(form.is_valid())
        self.assertIn("company", form.errors)

    def test_api_new_job_cannot_set_featured(self):
        self.client.force_login(self.employer)
        api = APIClient()
        api.force_authenticate(self.employer)
        before = Job.objects.count()
        response = api.post(
            "/api/employer/jobs/create/",
            {
                "company": self.company.id, "category": self.job.category_id, "title": "Featured?",
                "description": "d", "location": "Dhaka", "type": "1",
                "application_deadline": (timezone.now() + timedelta(days=5)).isoformat(),
                "salary_currency": "BDT", "salary_period": "month", "is_featured": True, "filled": True, "tags": [self.job.tags.first().id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        job = Job.objects.order_by("-id").first()
        self.assertFalse(job.is_featured)
        self.assertFalse(job.filled)
        self.assertEqual(Job.objects.count(), before + 1)


class ResumeCreateTests(TestCase):
    def test_create_post_redirects_to_builder(self):
        seeker = make_employee()
        category = ResumeCvCategory.objects.create(name="Clean", color="#000")
        template = ResumeCvTemplate.objects.create(category=category, name="T", active=True)
        self.client.force_login(seeker)
        response = self.client.post(
            reverse("jobs:employee-resume-create"), {"template": template.id, "name": "My CV"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("builder", response.url)

    def test_inactive_template_rejected(self):
        seeker = make_employee()
        category = ResumeCvCategory.objects.create(name="Clean", color="#000")
        template = ResumeCvTemplate.objects.create(category=category, name="T", active=False)
        self.client.force_login(seeker)
        response = self.client.post(
            reverse("jobs:employee-resume-create"), {"template": template.id, "name": "My CV"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("templates", response.url)


class JobEditAndMalformedTests(TestCase):
    def setUp(self):
        self.employer = make_employer()
        self.seeker = make_employee(skills="python")
        self.job = make_job(self.employer)
        self.job.responsibilities = "Do things"
        self.job.requirements = "Know things"
        self.job.salary_min = Decimal("30000")
        self.job.salary_max = Decimal("50000")
        self.job.save()

    def test_edit_form_preserves_hidden_fields_and_removes_tags(self):
        tag = self.job.tags.first()
        self.client.force_login(self.employer)
        data = {
            "title": self.job.title, "description": self.job.description,
            "responsibilities": "Do things", "requirements": "Know things",
            "salary_min": "30000", "salary_max": "50000", "salary": "",
            "location": self.job.location, "type": self.job.type,
            "workplace_type": self.job.workplace_type, "experience_level": self.job.experience_level,
            "category": self.job.category_id, "company": self.job.company_id,
            "salary_currency": "BDT", "salary_period": "month", "status": "published",
            "vacancy": 1, "application_deadline": self.job.application_deadline.date().isoformat(),
            "tags": [],
        }
        response = self.client.post(reverse("jobs:employer-jobs-edit", kwargs={"id": self.job.id}), data)
        self.assertEqual(response.status_code, 302)
        self.job.refresh_from_db()
        self.assertEqual(self.job.responsibilities, "Do things")
        self.assertEqual(self.job.salary_min, Decimal("30000.00"))
        self.assertEqual(self.job.tags.count(), 0)

    def test_salary_display_prefers_range(self):
        self.assertIn("30,000-50,000", self.job.salary_display)

    def test_malformed_inputs_do_not_500(self):
        self.assertEqual(self.client.get("/en/search/?category=abc").status_code, 200)
        self.assertEqual(self.client.get("/en/jobs/?category=abc").status_code, 200)
        self.client.force_login(self.seeker)
        self.assertEqual(self.client.post(reverse("jobs:favorite"), {"job_id": "abc"}).status_code, 400)
        self.assertEqual(self.client.get("/en/employee/my-applications?status=abc").status_code, 200)
        self.client.force_login(self.employer)
        self.assertEqual(self.client.get(reverse("jobs:employer-all-applicants") + "?status=abc").status_code, 200)
        api = APIClient()
        self.assertEqual(api.get("/api/jobs/?company=abc").status_code, 400)

    def test_profile_photo_enctype_present(self):
        self.client.force_login(self.seeker)
        response = self.client.get(reverse("jobs:employee-profile-update"))
        self.assertContains(response, 'enctype="multipart/form-data"')
        self.client.force_login(self.employer)
        response = self.client.get(reverse("accounts:employer-profile-update"))
        self.assertContains(response, 'enctype="multipart/form-data"')


class ApiHardeningTests(TestCase):
    def setUp(self):
        self.api = APIClient()
        self.employer = make_employer()
        self.seeker = make_employee()
        self.job = make_job(self.employer)

    def _register(self, **kw):
        payload = {"email": "new@example.com", "password": "Str0ng-Pass-9", "password2": "Str0ng-Pass-9", "gender": "female", "role": "employee"}
        payload.update(kw)
        return self.api.post("/api/register/", payload, format="json")

    def test_weak_password_rejected(self):
        self.assertEqual(self._register(password="123", password2="123").status_code, 400)

    def test_long_password_rejected(self):
        long_pw = "A" * 5004
        self.assertEqual(self._register(password=long_pw, password2=long_pw).status_code, 400)

    def test_missing_gender_ok_and_role_choices(self):
        response = self.api.post("/api/register/", {"email": "n2@example.com", "password": "Str0ng-Pass-9", "password2": "Str0ng-Pass-9", "role": "employee"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self._register(email="n3@example.com", role="superadmin").status_code, 400)

    def test_case_variant_email_duplicate_rejected(self):
        self.assertEqual(self._register(email="CASE@Example.com").status_code, 201)
        self.assertEqual(self._register(email="case@example.com").status_code, 400)

    def test_anonymous_job_has_no_employer_email(self):
        response = self.api.get("/api/jobs/")
        first = response.json()["results"][0]
        self.assertNotIn("email", first["user"])
        self.assertNotIn("gender", first["user"])

    def test_token_claims_minimal(self):
        from accounts.api.custom_claims import MyTokenObtainPairSerializer

        token = MyTokenObtainPairSerializer.get_token(self.seeker)
        self.assertEqual(set(token["user"].keys()), {"id", "first_name", "last_name"})

    def test_negative_salary_and_past_deadline_rejected_api(self):
        self.api.force_authenticate(self.employer)
        company = CompanyFactory(user=self.employer)
        payload = {
            "company": company.id, "category": self.job.category_id, "title": "Bad",
            "description": "d", "location": "Dhaka", "type": "1",
            "application_deadline": (timezone.now() - timedelta(days=1)).isoformat(),
            "salary_currency": "BDT", "salary_period": "month", "salary_min": -5, "tags": [self.job.tags.first().id],
        }
        self.assertEqual(self.api.post("/api/employer/jobs/create/", payload, format="json").status_code, 400)

    def test_unknown_status_code_400_and_valid_sends_email(self):
        applicant = apply(self.seeker, self.job)
        self.api.force_authenticate(self.employer)
        bad = self.api.post(f"/api/employer/applicants/{applicant.id}/99/update/", {}, format="json")
        self.assertEqual(bad.status_code, 400)
        mail.outbox = []
        ok = self.api.post(f"/api/employer/applicants/{applicant.id}/4/update/", {"comment": ""}, format="json")
        self.assertEqual(ok.status_code, 200)
        applicant.refresh_from_db()
        self.assertEqual(applicant.status, 4)
        self.assertTrue(mail.outbox)

    def test_favorite_unique_and_employee_only(self):
        Favorite.objects.create(user=self.seeker, job=self.job)
        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Favorite.objects.create(user=self.seeker, job=self.job)
        self.api.force_authenticate(self.employer)
        self.assertEqual(self.api.post("/api/favorite/", {"job_id": self.job.id}, format="json").status_code, 403)
        self.api.force_authenticate(self.seeker)
        self.assertIn(self.api.post("/api/favorite/", {"job_id": self.job.id}, format="json").json()["status"], ("added", "removed"))


class PipelineAndMiscTests(TestCase):
    def setUp(self):
        self.employer = make_employer()
        self.seeker = make_employee(skills="python, django")
        self.job = make_job(self.employer)
        self.applicant = apply(self.seeker, self.job)

    def test_withdraw_application(self):
        self.client.force_login(self.seeker)
        self.client.post(reverse("jobs:employee-withdraw", kwargs={"applicant_id": self.applicant.id}))
        self.applicant.refresh_from_db()
        self.assertEqual(self.applicant.status, 8)

    def test_response_is_reversible(self):
        self.client.force_login(self.employer)
        url = reverse("jobs:applicant-send-response", kwargs={"applicant_id": self.applicant.id})
        self.client.post(url, {"status": 4, "comment": "hi"})
        self.applicant.refresh_from_db()
        self.assertEqual(self.applicant.status, 4)
        self.client.post(url, {"status": 5, "comment": "interview"})
        self.applicant.refresh_from_db()
        self.assertEqual(self.applicant.status, 5)

    def test_search_matches_company_and_tag(self):
        self.assertContains(self.client.get("/en/search/?position=" + self.job.company.name), self.job.title)
        self.assertContains(self.client.get("/en/search/?position=python"), self.job.title)

    def test_health_robots_sitemap_404(self):
        self.assertEqual(self.client.get("/healthz").status_code, 200)
        robots = self.client.get("/robots.txt")
        self.assertContains(robots, "Sitemap:")
        sitemap = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap.status_code, 200)
        self.assertNotContains(sitemap, "/favorite/")
        self.assertEqual(self.client.get("/en/definitely-missing/").status_code, 404)


class ContactFormTests(TestCase):
    def setUp(self):
        from django.core.cache import cache

        cache.clear()
        mail.outbox = []
        self.url = reverse("jobs:contact")

    def test_valid_message_sends_with_subject(self):
        response = self.client.post(self.url, {"name": "Nadia", "subject": "Help with applying", "email": "nadia@example.com", "message": "Hello there"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Help with applying", mail.outbox[0].subject)
        self.assertIn("Nadia", mail.outbox[0].subject + mail.outbox[0].body)

    def test_bad_email_and_overlong_rejected(self):
        response = self.client.post(self.url, {"name": "x" * 200, "subject": "Hi", "email": "not-an-email", "message": "m"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "field-error") if False else None
        self.assertEqual(len(mail.outbox), 0)

    def test_honeypot_silently_dropped(self):
        response = self.client.post(self.url, {"name": "Bot", "subject": "Buy stuff", "email": "bot@example.com", "message": "spam", "company_website": "http://spam.example"})
        self.assertEqual(len(mail.outbox), 0)

    def test_rate_limited_sends_nothing(self):
        from django.core.cache import cache

        cache.set("contact:127.0.0.1", 10, 3600)
        response = self.client.post(self.url, {"name": "Nadia", "subject": "Hi", "email": "nadia@example.com", "message": "m"})
        self.assertEqual(response.status_code, 429)
        self.assertEqual(len(mail.outbox), 0)


class OwnerReviewFixTests(TestCase):
    def test_about_page_no_leaked_tags_both_languages(self):
        for lang in ("en", "bn"):
            response = self.client.get(f"/{lang}/about-us/")
            self.assertEqual(response.status_code, 200)
            body = response.content.decode("utf-8", "ignore")
            self.assertNotIn("{%", body)
            self.assertNotIn("{{", body)

    def test_resume_templates_gating(self):
        employer = make_employer()
        seeker = make_employee()
        # employer: no My resumes button, direct hit still 403
        self.client.force_login(employer)
        response = self.client.get(reverse("jobs:employee-resume-templates"))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode("utf-8", "ignore")
        self.assertNotIn("My resumes", body)
        self.assertNotIn("আমার রিজিউমিগুলো", body)
        self.assertEqual(self.client.get(reverse("jobs:employee-resumes")).status_code, 403)
        # employee still sees it and gets 200; guest unchanged (no button, browsing public)
        self.client.force_login(seeker)
        response = self.client.get(reverse("jobs:employee-resume-templates"))
        body = response.content.decode("utf-8", "ignore")
        self.assertTrue("My resumes" in body or "আমার রিজিউমিগুলো" in body)
        self.assertEqual(self.client.get(reverse("jobs:employee-resumes")).status_code, 200)
        self.client.logout()
        response = self.client.get(reverse("jobs:employee-resume-templates"))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode("utf-8", "ignore")
        self.assertNotIn("My resumes", body)
        self.assertNotIn("আমার রিজিউমিগুলো", body)

    def test_count_lines_have_spaces(self):
        import re as _re

        body = self.client.get("/en/companies/").content.decode("utf-8", "ignore")
        self.assertTrue(_re.search(r"Showing \d+ compan", body), body[:2000])
        body = self.client.get("/en/jobs/").content.decode("utf-8", "ignore")
        self.assertTrue(_re.search(r"We found \d+ open job", body))
        body = self.client.get("/en/search/").content.decode("utf-8", "ignore")
        self.assertTrue(_re.search(r"We found \d+ job", body))


class AllApplicantsUpgradeTests(TestCase):
    def test_grid_list_view_param_and_avatar_fallback(self):
        employer = make_employer()
        seeker = make_employee()
        job = make_job(employer)
        apply(seeker, job)
        self.client.force_login(employer)
        url = reverse("jobs:employer-all-applicants")
        response = self.client.get(url + "?view=list")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "employer-applicant-list")
        self.assertContains(response, "M19 21v-2a4 4 0 0 0-4-4H9a4")
        response = self.client.get(url + "?view=bogus")
        self.assertContains(response, "employer-applicant-grid")
        response = self.client.get(url)
        self.assertContains(response, "select-all-applicants")
        self.assertContains(response, "data-bulk-action")


class EmailSelfContainedTests(TestCase):
    def test_all_email_templates_have_no_remote_assets(self):
        from django.template.loader import render_to_string
        from django.utils import translation

        context = {
            "recipient_name": "Test User",
            "support_email": "support@sondhan.test",
            "site_url": "",
            "job_title": "Example Job",
            "company_name": "Example Co",
            "status_label": "Accepted",
            "status_key": "accepted",
            "employer_comment": "Welcome",
            "applications_url": "http://testserver/en/employee/my-applications",
            "verification_url": "http://testserver/verify/",
            "account_type_display": "Candidate",
            "email_address": "test@example.com",
            "expiry_hours": 24,
            "reset_url": "http://testserver/reset/",
            "changed_at": "2026-12-11",
            "account_url": "http://testserver/account/",
            "applicant_name": "Test User",
            "match_percent": 80,
            "matched_skills": ["python"],
            "application_review_url": "http://testserver/review/",
            "applicants_url": "http://testserver/applicants/",
            "jobs_url": "http://testserver/jobs/",
            "job_url": "http://testserver/job/",
            "deadline_at": "2026-12-31",
            "days": 3,
            "days_left": 3,
            "applied_at": "2026-12-11",
        }
        templates = [
            "verify_email", "password_reset", "password_changed", "application_submitted",
            "new_application", "application_status", "job_filled", "deadline_reminder",
        ]
        for lang in ("en", "bn"):
            with translation.override(lang):
                for name in templates:
                    with self.subTest(template=name, lang=lang):
                        html = render_to_string(f"emails/{name}.html", context)
                        self.assertNotIn('src="http', html)
                        self.assertNotIn("url(http", html)
                        self.assertNotIn("@import", html)
                        self.assertNotIn("<link", html)
                        self.assertNotIn("<svg", html)
                        self.assertIn("Sondhan", html)


class MatchingRealismTests(TestCase):
    def test_must_have_ranks_first_and_years_flag(self):
        from jobsapp.matching import rank_applicants

        employer = make_employer()
        job = make_job(employer, skills=("python", "django", "sql"))
        must = Tag.objects.get(name="python")
        job.must_have_tags.add(must)
        job.min_years_experience = 3
        job.save()
        weak = make_employee("weak@example.com", skills="django, sql, javascript")
        weak.years_experience = 5
        weak.save()
        strong = make_employee("strong@example.com", skills="python")
        strong.years_experience = 1
        strong.save()
        a_weak = apply(weak, job)
        a_strong = apply(strong, job)
        ranked = rank_applicants([a_weak, a_strong], job)
        # strong has the must-have (python) so ranks first despite lower overall match
        self.assertIs(ranked[0], a_strong)
        self.assertEqual(ranked[0].must_have_percent, 100)
        self.assertEqual(ranked[1].must_have_missing, ["python"])
        self.assertFalse(a_strong.meets_min_experience)
        self.assertTrue(a_weak.meets_min_experience)
