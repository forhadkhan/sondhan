# Sondhan: architecture

> **Keep this file current.** Any change to apps, models, URLs, settings, templates, static assets, i18n or tooling
> must update the matching section here in the same commit (see AGENTS.md). Last reviewed: 2026-12-11 (TODO P0/P1/P2 implementation, Django 6.1.4).

Sondhan is a skill-first job portal: employers publish openings, candidates build a profile of skills and apply.
It is a **demo** that is presented as deployment-ready.

## 1. Stack

| Layer | Choice |
|---|---|
| Language / framework | Python 3.12 or newer, Django 6.1.4 (server-rendered templates) |
| Database | SQLite (`db.sqlite3`, committed as a demo seed); no other database is configured |
| Front end | Bootstrap 4 + one theme (`static/css/style.default.css`, minified, do not edit) + our own CSS |
| API | Django REST Framework, SimpleJWT, drf-yasg (Swagger at `/api/swagger`) |
| Static files | WhiteNoise |
| i18n | `LocaleMiddleware`, URL prefix `/en/` and `/bn/`, `locale/bn/LC_MESSAGES/django.po` and `.mo` |
| Fonts | self-hosted: Inter (English), Noto Sans Bengali (Bangla), in `static/fonts`, wired by `static/css/fonts.css` |
| Tests | Django test runner, factory_boy, Faker (`tests/`, 212 tests) |

Runs on Windows 10, Linux, macOS (`setup.bat`, `run.bat`, `docs/RUN-ON-WINDOWS.md`). No compiler needed.

## 2. Repository layout

```
sondhan/
  jobs/            project package: settings.py, urls.py, wsgi.py, sitemaps.py
  accounts/        custom User (employee / employer role), auth views, forms, REST API
  jobsapp/         core domain: Company, Job, Applicant, Favorite; views, forms, filters, REST API, mgmt commands
  resume_cv/       resume builder: ResumeCvCategory, ResumeCvTemplate, ResumeCv, PDF export
  categories/      Category model + REST list
  tags/            Tag model (skills) + REST
  utils/           shared helpers
  templates/       all HTML (base.html, home.html, accounts/, jobs/, resumes/, flatpages/)
  static/          css/, js/, img/, fonts/ (served live in dev)
  locale/bn/       Bangla translations (.po source, .mo compiled)
  tests/           test_branding.py, test_home_page.py, test_bangla.py, test_todo_regressions.py, per-app tests, factories
  docs/            ARCHITECTURE.md, DESIGN.md, DEPLOY-FREE.md, RUN-ON-WINDOWS.md, TEST-PLAN.md
  Dockerfile docker-compose.yml entrypoint.sh  the one deploy path (gunicorn + WhiteNoise); Procfile for PaaS
  PRODUCT.md       product and design principles
  TODO.md / AGENTS.md   work list and rules for agents
```

Outside `sondhan/` (in `~/artifacts/fyp`): `proposal/`, `report/` (86-page report), `presentation/` (deck, print PDF,
handout), `tools/` (docx build scripts), `assets/`, `others/`. These document the project and quote its test count,
screenshots and feature list, so they go stale when the app changes (see TODO.md).

## 3. Domain model

```
User (accounts) ── role: employee | employer
 ├─ Company (jobsapp)            employer owns companies
 │    └─ Job                     company + category + tags (M2M Tag), type, workplace, experience level,
 │         │                     salary range and period, status (draft / published / closed) plus a `filled` flag, created_at
 │         ├─ Applicant          user + job + cover note/resume/screening, pipeline status (1 pending, 4 shortlisted,
 │         │                       5 interview, 6 offer, 2 accepted, 7 hired, 3 rejected, 8 withdrawn), employer
 │         │                       comment (sent) + internal note, interview fields, status_changed_at
 │         └─ Favorite           user + job (unique per user), soft delete
 ├─ Notification / SavedSearch / FollowCompany / SavedCandidate / ReportJob
 │                              in-app notifications, daily-digest saved searches, follows, talent pool, reports
 ├─ ResumeCv (resume_cv)         user + ResumeCvTemplate (+ ResumeCvCategory), HTML saved from the builder
 └─ profile fields on User       skills, avatar, phone, location, headline, summary, experience, education,
                                   portfolio, preferences, opt-in profile_public, email_verified/pending_email
Category, Tag                    reference data used to filter and match
```

Skill match: employer lists tags on a Job; an applicant's profile skills are compared to produce the match score
shown to the employer.

## 4. Request flow and URLs

`jobs/urls.py` wraps everything in `i18n_patterns`, so every page lives under `/en/...` and `/bn/...`.

| App | Routes (names) |
|---|---|
| jobsapp | `/` home, `jobs/`, `jobs/<id>/`, `search/`, `companies/`, `companies/<id>/`, `companies/featured/`, `about-us/`, `apply-job/<id>/`, `favorite/` |
| jobsapp, employer | `employer/` dashboard, `analytics/`, `all-applicants/`, `applicants/<job>/`, `jobs/create/`, `jobs/<id>/edit/`, `company/create/`, `company/<id>/edit/`, `mark-filled/<job>/`, `send-response/<applicant>` |
| jobsapp, employee | `employee/my-applications`, `employee/favorites` |
| accounts | `employee/register/`, `employer/register/`, `login/`, `logout/`, `employee/profile/update/`, `employer/profile/update/` |
| resume_cv | `templates`, `resume-cv/create`, `templates/builder/<code>`, `resumes/`, `download-as-pdf/<id>/` |
| outside i18n | `admin/`, `i18n/setlang`, `sitemap.xml/`, `api/...` (REST + `swagger`), resume builder load/update endpoints |

No social login: `social_django`, its URL/backends/pipeline, the social-auth API endpoint and the requirements
entries were removed (2026-12). Company LinkedIn/Facebook URL fields are kept deliberately and shown on the
company page. `rest_framework.authtoken` was also dropped; SimpleJWT + token blacklist remain (rotation).

## 5. Front end

- `templates/base.html`: slim sticky navbar (Jobs, Companies, Resume builder; right side: Language dropdown, Login, one
  filled Register button for guests; signed in, an avatar/name dropdown by role with an identity header and a POST
  Log out), messages, four-column footer, script includes. Under 992px the navbar collapses to one panel where the
  account, register and language menus are open lists (no second tap). `templates/lang_selector.html` shows the current
  language code, posts to `set_language` and restores the scroll position via `sessionStorage`.
- `templates/jobs/employee/_tabs.html`: shared Resumes / Applications / Favorites / Profile tabs; the active tab comes
  from `request.resolver_match.url_name`, so it stays correct on every page that includes it.
- `templates/home.html`: hero (bundled SVG `static/img/hero-skill-match.svg`, search box with `.field-divided`),
  stat cards, three feature cards, categories, latest jobs, "posted this month", emerald CTA band
  (`section.section-divider`), how it works, journey block. Most of its styling is an inline `<style>` block.
- CSS order of authority: `style.default.css` (theme, minified) < page CSS (`jobs-browse`, `employer`, `employee`,
  `company`, `resumes`, `about`, `job-form`, `auth`) < **`custom.css`** (design system block: `--sd-*` tokens, type
  scale, buttons, forms, cards, badges, tables, pagination; plus the Bangla reset). New styling belongs in tokens and
  shared rules in `custom.css`, not in one-off overrides.
- Brand tokens: emerald `#0B6E4F` (hover `#095a41`), saffron `#F4A300`, ink `#14231C`, paper `#F6F4EC`, sage `#DDE9E1`,
  muted `#5B6B63`, border `#D5DDD7`. Headings are sentence case; small uppercase only for 12px eyebrow labels.
- Bangla: `html[lang="bn"] *` forces `letter-spacing: normal` and `text-transform: none` (conjuncts break otherwise).
- All external runtime dependencies are now self-hosted in `static/vendor/`: toastr, select2. TinyMCE was removed
  (plain textareas with linebreaks are used instead). The IE shims (html5shiv, respond) were deleted.
- The Django cached template loader means template edits need a server restart; static files are live.

## 6. Internationalisation

Strings use `{% trans %}` / `{% blocktrans %}` in templates; Python model choices, form labels/errors and flash
messages use `gettext_lazy`/`gettext`. Coverage: all templates were swept for `{% trans %}` in the 2026-12 TODO
pass (mixed `{{ }}` sentences still fall back to English in Bangla where they were not converted to blocktrans).
Workflow:
`python manage.py makemessages -l bn --ignore venv --no-obsolete --no-wrap` -> edit `locale/bn/LC_MESSAGES/django.po` -> `python manage.py compilemessages -l bn`
(or `msgfmt -o django.mo django.po`). **Coverage today: every template carries trans tags and the catalogue holds 719 project msgids, all translated to Bangla (0 fuzzy, 0 untranslated); `tests/test_bangla.py` renders each public `/bn/...` page and asserts Bangla text. Visual
Bangla check per page is in `TOTEST.md`.**

## 7. Configuration and data

- `jobs/settings.py`: reads `.env` through django-environ; SQLite by default; `LANGUAGES` en and bn; `LOCALE_PATHS`.
- Demo data: `python manage.py setup_demo` (users, company "Demo Tech Ltd", 5 jobs, applicants) and
  `seed_portal_data` (categories, tags). Demo accounts are printed by `setup_demo`.
- Email: env configured (`EMAIL_*` in `.env`, mapped to Django 6.1's `MAILERS` dict in settings; SMTP options only when
  the smtp backend is selected); a real Gmail SMTP send was verified on 2026-12-11. All email types are wired as
  multipart (`EmailMultiAlternatives` with `.txt` + `.html`): verify, password reset/changed, application
  submitted/new, application status (web and API), job filled, deadline reminder. `send_job_alerts` (daily digest
  for saved searches/follows + employer deadline reminders) is a management command the owner schedules. HTML
  email templates live in `templates/emails/` (`base.html` skeleton + 8 types; see `docs/DESIGN.md`
  section 9). All types are wired (see above). Reset links are built from the request host, not the sites-framework record.

## 8. Running, testing, shipping

- Run: `python manage.py migrate && python manage.py runserver` (or `run.bat` on Windows).
- Test: `python manage.py test` (212 tests; `test_branding.py` guards branding, hero, footer and no-social-login markup;
  `test_todo_regressions.py` covers the 2026-12-11 review fixes).
- Deploy: one path, `Dockerfile` + `entrypoint.sh` (migrate, collectstatic, gunicorn) + `docker-compose.yml` (web only,
  named volumes for static/media/db). `docs/DEPLOY-FREE.md` covers the free PythonAnywhere route. Security settings
  (`SECURE_*`, HSTS, secure cookies, `CSRF_TRUSTED_ORIGINS`, proxy header) turn on when `DEBUG=False`; the CSP
  decision is **report-only** (`SECURE_CSP_REPORT_ONLY`) because templates still use inline scripts/styles.
  `/healthz`, `/robots.txt`, `/favicon.ico`, branded `404.html`/`500.html`, and a live-only `/sitemap.xml` are served.
  The dev `SECRET_KEY` fallback is refused when `ALLOWED_HOSTS` is not loopback-only.
- Public job visibility is one scope: `Job.objects.live()` (published, not filled, deadline future). Non-live jobs
  404 on detail to non-owners and reject applications on web and API (job always from the URL). Salary display is
  `Job.salary_display` (range first, single figure second, no decimals).
- API: default pagination (page size 20), scoped auth throttling (`auth` = 10/min on register/login), web
  login/reset cache counters (locmem note: multi-process deploys need a shared cache), anonymous/employer
  minimisation (`PublicUserSerializer` for job payloads and JWT claims), Swagger UIs gated to staff/DEBUG.
- Hand-off bundle: `git archive --format=zip --prefix=sondhan/ -o ../sondhan.zip HEAD` from `sondhan/`.

## 9. Known gaps (hand-over audit, 2026-11-24)

P0 blockers are resolved: resume templates are seeded and protected; PDF export works with a pure-Python writer;
favorite, logout and mark-filled use POST+CSRF; static files work with `DEBUG=False` via WhiteNoise; media files
are served in production; all external deps are vendored.

Implemented 2026-12-11 from the four reviews: P0 security/live-job/resume/edit-field/malformed-input fixes, P1
deployment hardening + bilingual sweep + apply/pipeline/search/profile work, and most P2 (candidate search,
alerts/notifications, lifecycle controls, screening questions, account basics). Deliberately deferred: team
accounts (needs a membership sweep), must-have/nice-to-have skills and years matching, full phone resume editor,
report/proposal/deck rebuild (see `TOTEST.md` and `TODO.md`).
Deliberate choices kept: resume templates list is public to guests (marketing page; create is login-gated);
categories/tags are admin/`setup_demo` managed with no public create UI.

## 10. Known limits

SQLite only in the demo; no real SMTP; social login not configured; Windows 10 run not verified on a physical PC;
the name "Sondhan" is not checked for uniqueness; hero artwork is derived from a third-party illustration file
(confirm its licence before any public release).
