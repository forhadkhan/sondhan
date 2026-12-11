from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from jobsapp.matching import parse_skills, rank_applicants, skill_match
from tests.jobsapp.helpers import PASSWORD, apply, make_employee, make_employer, make_job


class SkillMatchFunctionTests(SimpleTestCase):
    def test_parse_skills_ignores_case_spaces_and_empty_items(self):
        self.assertEqual(parse_skills(" Python ,django,, SQL ;Git"), {"python", "django", "sql", "git"})

    def test_parse_skills_empty(self):
        self.assertEqual(parse_skills(""), set())
        self.assertEqual(parse_skills(None), set())

    def test_full_partial_and_no_match(self):
        self.assertEqual(skill_match(["Python", "SQL"], ["python", "sql", "git"])[0], 100)
        self.assertEqual(skill_match(["python", "sql", "git", "css"], ["python"])[0], 25)
        self.assertEqual(skill_match(["python"], ["java"])[0], 0)

    def test_job_without_skills_has_no_score(self):
        self.assertEqual(skill_match([], ["python"]), (None, [], []))

    def test_matched_and_missing_lists(self):
        percent, matched, missing = skill_match(["python", "sql", "git"], ["sql", "python"])
        self.assertEqual((percent, matched, missing), (67, ["python", "sql"], ["git"]))


class SkillMatchViewTests(TestCase):
    def setUp(self):
        self.employer = make_employer()
        self.job = make_job(self.employer)
        self.low = make_employee("low@example.com", skills="java", first_name="Low")
        self.high = make_employee("high@example.com", skills="Python, Django, SQL, Git", first_name="High")
        self.mid = make_employee("mid@example.com", skills="python, sql", first_name="Mid")
        # applied in this order: low first, so sorting has to change the order
        for user in (self.low, self.high, self.mid):
            apply(user, self.job)

    def test_rank_applicants_sorts_best_first(self):
        ranked = rank_applicants(self.job.applicants.select_related("user"), self.job)
        self.assertEqual([a.match_percent for a in ranked], [100, 50, 0])
        self.assertEqual([a.user.email for a in ranked], ["high@example.com", "mid@example.com", "low@example.com"])

    def test_applicant_list_shows_score_and_order(self):
        self.client.login(email=self.employer.email, password=PASSWORD)
        response = self.client.get(reverse("jobs:employer-dashboard-applicants", args=[self.job.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Skill match 100%")
        self.assertContains(response, "Skill match 50%")
        self.assertContains(response, "Skill match 0%")
        body = response.content.decode()
        self.assertLess(body.index("High"), body.index("Mid"))
        self.assertLess(body.index("Mid"), body.index("Low"))

    def test_job_without_skills_shows_not_available(self):
        job = make_job(self.employer, skills=())
        apply(self.low, job)
        self.client.login(email=self.employer.email, password=PASSWORD)
        response = self.client.get(reverse("jobs:employer-dashboard-applicants", args=[job.id]))
        self.assertContains(response, "not available")

    def test_other_employer_cannot_see_applicants(self):
        other = make_employer("other@example.com")
        self.client.login(email=other.email, password=PASSWORD)
        response = self.client.get(reverse("jobs:employer-dashboard-applicants", args=[self.job.id]))
        self.assertEqual(response.status_code, 404)

    def test_employee_cannot_open_applicant_list(self):
        self.client.login(email=self.high.email, password=PASSWORD)
        response = self.client.get(reverse("jobs:employer-dashboard-applicants", args=[self.job.id]))
        self.assertEqual(response.status_code, 403)

    def test_anonymous_is_sent_to_login(self):
        response = self.client.get(reverse("jobs:employer-dashboard-applicants", args=[self.job.id]))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_detail_page_shows_score(self):
        applicant = self.job.applicants.get(user=self.mid)
        self.client.login(email=self.employer.email, password=PASSWORD)
        response = self.client.get(reverse("jobs:applied-applicant-view", args=[self.job.id, applicant.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "50%")
        self.assertContains(response, "django, git")


class ProfileSkillsFormTests(TestCase):
    def setUp(self):
        self.user = make_employee()
        self.client.login(email=self.user.email, password=PASSWORD)
        self.url = reverse("accounts:employee-profile-update")

    def post(self, skills):
        return self.client.post(
            self.url, {"first_name": "Sam", "last_name": "Seeker", "gender": "male", "skills": skills}
        )

    def test_skills_are_saved_and_cleaned(self):
        self.assertEqual(self.post(" python ,, sql ").status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.skills, "python, sql")

    def test_too_many_skills_rejected(self):
        response = self.post(",".join(f"s{i}" for i in range(31)))
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.skills, "")

    def test_oversized_skills_rejected(self):
        self.assertEqual(self.post("x" * 301).status_code, 200)
        self.assertEqual(self.post("y" * 41).status_code, 200)
