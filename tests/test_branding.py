import re
from pathlib import Path

from django.conf import settings
from django.contrib import admin
from django.core import mail
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from tests.jobsapp.helpers import apply, make_employee, make_employer, make_job

# Written in pieces so this file itself never contains the upstream name or the old colours.
FORBIDDEN = ("django" + "-jobs", "manju" + "rulhoque", "Manju" + "rul", "info@" + "django")
OLD_COLOURS = ("2b90" + "d9", "17a2" + "b8")
STATIC = Path(settings.BASE_DIR) / "static"


class BrandPagesTests(TestCase):
    def test_title_and_footer_carry_the_product_name(self):
        response = self.client.get("/en/")
        self.assertContains(response, "- Sondhan</title>")
        self.assertContains(response, "Sondhan.</p>")
        self.assertContains(response, "support@sondhan.test")

    def test_pages_show_no_upstream_name_or_contact(self):
        for url in ("/en/", "/en/login/", "/en/about-us/", "/bn/"):
            html = self.client.get(url).content.decode()
            for word in FORBIDDEN:
                self.assertNotIn(word, html, f"{word} on {url}")

    def test_login_page_has_no_social_login_buttons(self):
        html = self.client.get("/en/login/").content.decode()
        for word in ("Facebook", "Google", "LinkedIn", "GitHub", "social-auth"):
            self.assertNotIn(word, html)

    def test_bangla_pages_use_the_bangla_name(self):
        response = self.client.get("/bn/")
        self.assertContains(response, "সন্ধান")

    def test_logo_and_favicons_are_linked_and_exist(self):
        html = self.client.get("/en/").content.decode()
        for name in ("logo.svg", "favicon.svg", "favicon.ico", "apple-touch-icon.png"):
            self.assertIn(f"img/{name}", html)
            self.assertTrue((STATIC / "img" / name).exists(), name)
        self.assertNotIn("logo-small", html)

    def test_admin_titles(self):
        self.client.get("/en/")  # loads the url conf
        self.assertEqual(admin.site.site_header, "Sondhan administration")
        self.assertEqual(admin.site.site_title, "Sondhan admin")


class BrandConfigTests(TestCase):
    def test_default_sender_is_the_placeholder_address(self):
        # The from address comes from the environment (a real deployment sets
        # its own); the branding lock is the Sondhan display name.
        self.assertTrue(settings.DEFAULT_FROM_EMAIL.startswith("Sondhan <"))
        self.assertTrue(settings.DEFAULT_FROM_EMAIL.endswith(">"))

    @override_settings(DEFAULT_FROM_EMAIL="Sondhan <noreply@sondhan.test>")
    def test_status_email_is_signed_sondhan(self):
        from jobsapp.notifications import notify_applicant_status_changed

        employer = make_employer("boss@example.com")
        seeker = make_employee("seeker@example.com", skills="python")
        job = make_job(employer)
        applicant = apply(seeker, job, status=2)
        notify_applicant_status_changed(applicant)
        message = mail.outbox[0]
        self.assertTrue(message.subject.startswith("Sondhan: "))
        self.assertIn("Sondhan\nSkill-first hiring", message.body)
        self.assertEqual(message.from_email, "Sondhan <noreply@sondhan.test>")


class PaletteTests(TestCase):
    def test_palette_is_defined_once_in_the_main_stylesheet(self):
        css = (STATIC / "css" / "custom.css").read_text(encoding="utf-8")
        for token, value in (
            ("--sd-primary", "#0B6E4F"),
            ("--sd-primary-hover", "#095A41"),
            ("--sd-accent", "#F4A300"),
            ("--sd-ink", "#14231C"),
            ("--sd-paper", "#F6F4EC"),
            ("--sd-sage", "#DDE9E1"),
            ("--sd-muted", "#5B6B63"),
            ("--sd-border", "#D5DDD7"),
        ):
            self.assertRegex(css, re.escape(token) + r":\s*" + re.escape(value))

    def test_old_blue_and_teal_are_gone_from_our_css(self):
        for path in (STATIC / "css").glob("*.css"):
            text = path.read_text(encoding="utf-8").lower()
            for colour in OLD_COLOURS:
                self.assertNotIn(colour, text, path.name)

    def test_white_on_emerald_contrast_is_at_least_4_5(self):
        def lum(hexcolor):
            rgb = [int(hexcolor[i : i + 2], 16) / 255 for i in (1, 3, 5)]
            lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
            return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

        ratio = 1.05 / (lum("#0B6E4F") + 0.05)
        self.assertGreaterEqual(ratio, 4.5)


class FontTests(SimpleTestCase):
    """English uses Inter, Bangla uses Noto Sans Bengali, both bundled (no Google Fonts call)."""

    def test_font_files_are_bundled(self):
        for name in ("inter-latin.woff2", "inter-latin-ext.woff2", "noto-sans-bengali.woff2"):
            self.assertTrue((STATIC / "fonts" / name).is_file(), name)

    def test_fonts_css_names_both_families(self):
        css = (STATIC / "css" / "fonts.css").read_text(encoding="utf-8")
        self.assertIn('"Inter"', css)
        self.assertIn('"Noto Sans Bengali"', css)
        self.assertIn('html[lang="bn"]', css)

    def test_no_old_fonts_or_external_font_calls(self):
        for path in list((STATIC / "css").glob("*.css")) + list((Path(settings.BASE_DIR) / "templates").rglob("*.html")):
            text = path.read_text(encoding="utf-8")
            for bad in ("Montserrat", "Roboto", "fonts.googleapis.com"):
                self.assertNotIn(bad, text, path.name)

    def test_bangla_keeps_letter_spacing_normal(self):
        css = (STATIC / "css" / "custom.css").read_text(encoding="utf-8")
        self.assertIn('html[lang="bn"] *', css)
        self.assertIn("letter-spacing: normal !important", css)


class HeroTests(TestCase):
    def test_home_uses_bundled_hero_illustration(self):
        svg = Path(settings.BASE_DIR) / "static" / "img" / "hero-skill-match.svg"
        self.assertTrue(svg.exists())
        html = self.client.get(reverse("jobs:home")).content.decode()
        self.assertIn("img/hero-skill-match.svg", html)
        self.assertIn("field-divided", html)
