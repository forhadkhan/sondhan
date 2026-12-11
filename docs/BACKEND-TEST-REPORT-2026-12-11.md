# Sondhan backend test report — 2026-12-11

Read-only backend audit: security, features, and API. No source code, settings, or
database was changed by this audit. The only file written is this report.
(Worktree note: unrelated edits to `TODO.md` and three `docs/*REVIEW*` files appeared
during the audit from parallel review work at 21:46–21:51; they are not part of this
audit and were left untouched. Where they independently found the same defects —
draft visibility, resume-create 500, `?status=abc` 500 — this report corroborates
them from its own probes.)

## How it was tested

| Method | Detail |
|---|---|
| Existing suite | `./venv/bin/python manage.py test` — **172 tests, OK** (1.7 s) |
| Django checks | `manage.py check` clean; `makemigrations --check --dry-run` no drift; `pip check` clean |
| Deploy check | `manage.py check --deploy` (see F-09) |
| Dependency audit | `pip-audit` over the venv freeze and over `requirements.txt` — **no known vulnerabilities** |
| Live probe harness | Ephemeral Django test database (`DiscoverRunner.setup_databases`, in-memory) + Django/DRF test clients; repository DB untouched, uploads went to the temp media root the test settings already use. **172 behavioural check lines + 31 API route lines** (probe log), plus a 7-check follow-up probe for exceptions |
| Static review | Every model, view, form, API view/serializer/permission, URLconf, settings, templates for `\|safe`/forms, deployment files |

Test-suite coverage by area (172 tests): accounts 61 (incl. 18 in
`tests/accounts/test_security.py`, 9 password-flow), jobsapp 70 (api-views 16,
skill-match 15, actions 9, status-email 6, analytics 4, views 4, forms 2,
models 5, serializers 3, setup-demo 6), resume_cv 15, tags 1, bangla/branding/home 25.

## Verdict summary

The core access-control model is sound (ownership and role checks held everywhere
they were probed cross-user), CSRF/redirect/upload handling is mostly correct, and
the test suite is green. But there are **4 high-impact defects**, **1 conditional
critical configuration risk**, **1 broken core feature**, and a cluster of
medium issues (no throttling, weak API registration, missing deployment hardening,
500s on malformed input) that must be fixed before the app is presented as
deployment-ready — several are already tracked in `TODO.md`/parallel reviews.

Severity counts: **High 4 · Conditional-critical config 1 · Functional-high 1 ·
Medium 6 · Low/info 10.**

---

## High findings

### H-01 · Stored XSS via company "culture & benefits" — `|safe` rendering
`templates/jobs/company/detail.html:61` renders
`{{ company.culture_benefits|safe|linebreaks }}`. The field is a plain textarea in
`CompanyForm` (`jobsapp/forms.py:113-121`) and in the API write serializer
(`jobsapp/api/serializers.py:40-58`), so any employer account can store
`<script>alert(1)</script><img src=x onerror="alert(2)">` in it.
**Verified:** anonymous `GET /en/companies/<id>/` returned both payloads verbatim.
This is the only `|safe` in the template tree (description on the same page uses
plain `|linebreaks` and is escaped). Fix: drop `|safe` (lose inline HTML) or
sanitise with a real allowlist sanitiser; do not hand-roll one.

### H-02 · Employee can promote themselves to employer via the profile API
`UserSerializer` (`accounts/api/serializers.py:11-14`) excludes
`password/groups/permissions/is_staff/is_active/is_superuser/last_login` — but not
`role` (or `email`). `EditEmployeeProfileAPIView`
(`accounts/api/views.py:31-37`) is a `RetrieveUpdateAPIView` with `partial=True`
forced by the serializer, so a JWT employee can
`PUT /api/employee/profile/ {"role": "employer"}`.
**Verified:** 200, `role` changed `employee → employer` in the DB (`is_staff`/
`is_superuser` correctly ignored). A promoted account then passes every
`IsEmployer`/employer-page gate and can create its own companies/jobs.
Fix: make `role` read-only in `UserSerializer` (and audit `email`, `date_joined`).

### H-03 · Web job create/edit accepts another employer's company (IDOR)
`CreateJobForm.__init__` accepts `user=None` (`jobsapp/forms.py:32`) and never
restricts the `company` queryset to that user; neither `JobCreateView`
(`jobsapp/views/employer.py:109-133`) nor `JobUpdateView` passes the current user.
**Verified:** employer 1 created a job bound to employer 2's company (302), and
edited their own job to re-point it at employer 2's company (302) — job owner and
company owner diverge. The API side is safe by contrast: `NewJobSerializer`
scopes the queryset and validates ownership (`jobsapp/api/serializers.py:122-134`),
verified 400 for another employer's company.
Related tampering in the same form (verified): `filled=true`, `is_featured=true`,
`status=draft` all accepted at creation. Fix: scope the form's company queryset
to `request.user` (pass `user=` from both views) and exclude `filled`/
`is_featured` from the form.

### H-04 · Draft, closed and expired jobs are public — and applicable-to
`JobManager.unfilled()` (`jobsapp/manager.py:8-9`) filters only `filled=False`;
nothing on the public side filters `status` or `application_deadline`.
**Verified (anonymous):** draft/closed/expired job titles appear on home, search,
job list and company detail; **detail pages for draft, closed, filled and expired
jobs all return 200** (`JobDetailsView` has no status filter,
`jobsapp/views/home.py:90-109`); the public API list contains draft/closed/expired
and draft/closed detail return 200 (`jobsapp/api/views/common.py:18-26`).
**Verified applying:** web and API applications succeed against draft, closed,
filled **and** expired jobs (201/302, `Applicant` row created) — neither
`ApplyJobView`/`ApplyJobForm` (`jobsapp/views/home.py:112-152`,
`jobsapp/forms.py:91-94`) nor `ApplyJobApiView`/`ApplyJobSerializer`
(`jobsapp/api/views/employee.py:12-25`, `jobsapp/api/serializers.py:140-148`)
checks status/filled/deadline. The web apply view also trusts the POSTed `job`
field over the URL id (verified: URL=published, body=draft applied to the draft).
Fix: a single `live()`/`published()` manager scope for all public querysets
(web + API + company detail + sitemap), detail 404 for non-live jobs to
non-owners, and server-side liveness checks in both apply paths (derive the job
from the URL, ignore the body value).

### C-01 · Conditional-critical: current config signs tokens with a committed, known key
`jobs/settings.py:23-29`: with an empty `SECRET_KEY` and `DEBUG=True`, a
throw-away key hard-coded in the repo is used. The local `.env` indeed has an
empty `SECRET_KEY` and `DEBUG=True`, so the running dev instance's
`SECRET_KEY` **is** that committed string (verified programmatically, value not
reproduced here).
**Verified:** a hand-crafted SimpleJWT access token for an employer, signed with
that known string and no password, got `200` on `/api/employer/dashboard/`;
the same forgery with a wrong key got `401` (control). Whoever knows the repo
can forge JWTs for any user id on any instance run this way. (The same key also
signs password-reset tokens, but forging those additionally needs the victim's
current password hash, so JWT forgery is the practical exploit.)
Scope: `DEBUG=False` without a key raises `ImproperlyConfigured` (good guard,
`jobs/settings.py:28-29`), so a correctly configured deployment is not exposed.
But "run it as-is and put it on a URL" is fully forgeable. Fix before any demo
deployment: set a real `SECRET_KEY` in `.env` even for local demos that leave
the machine, and consider refusing the fallback when `ALLOWED_HOSTS` is not
loopback-only.

### F-01 · Functional-high: resume creation 500s after saving (NoReverseMatch)
`ResumeCVCreateView.post` redirects to `reverse_lazy("resume_cv:builder")` /
`"resume_cv:templates"` (`resume_cv/views.py:53,55`), but the `resume_cv`
namespace is never registered — `resume_cv/urls.py` is an orphan module (nothing
includes it; the live routes are `jobs:employee-resume-builder` etc. in
`jobsapp/urls.py:54-59`).
**Verified:** `reverse("resume_cv:builder")` → `NoReverseMatch: 'resume_cv' is
not a registered namespace`; POSTing the templates-page create form (active
*and* inactive template) returns **500 with the `ResumeCv` row already created**.
The builder is still reachable afterwards from the resumes list, which is
presumably why it went unnoticed. The 172-test suite never POSTs to create
(`tests/resume_cv/test_views.py` covers builder/load/update/PDF only) — add a
create-flow test. Fix: use the `jobs:` names (or register the namespace
deliberately), and validate `template.active=True` server-side (currently a
tampered inactive-template POST is accepted by the form —
`resume_cv/forms.py:6-9` — moot while the endpoint 500s, but fix together).

---

## Medium findings

### M-01 · No throttling, lockout or CAPTCHA anywhere
`REST_FRAMEWORK` (`jobs/settings.py:183-190`) defines no throttle classes/rates;
no code mentions throttling/lockout/captcha. **Verified:** 6 wrong-password web
logins → all 200 (form error), 6 wrong API logins → all 401, no lockout (correct
login still works immediately after); 1 + 3 password-reset POSTs → 4 reset mails
sent. Consequences: credential stuffing against web + API login, reset-mail
spam/harassment, and unmetered password hashing on register/login (CPU).
Fix: DRF throttles on login/register/reset endpoints, a web login attempt limit
(e.g. django-axes or cache-counter), and reset-request throttling.

### M-02 · API registration bypasses password policy and user integrity rules
`UserCreateSerializer` (`accounts/api/serializers.py:17-44`) never calls
`validate_password` and sets no max length. **Verified:** password `"123"` →
201 created; a 5,004-character password → 201 (the web forms cap at 128,
`accounts/forms.py:17-27` — an attacker-controlled PBKDF2 input-length DoS
lever on the API). Also verified on `/api/register/`:
- arbitrary `role` strings accepted and stored (`"superadmin"` → 201; the model
  field has no `choices`, `accounts/models.py:20-22`);
- missing `gender` → **500** (`validated_data["gender"]` KeyError, line 39);
  missing `role` correctly 400;
- case-variant duplicate emails: `CaseTest@Example.com` then
  `casetest@example.COM` → both 201, two accounts (`validate_email` is exact-match,
  line 31-34, and `create()` bypasses the manager's `normalize_email`). Both
  accounts share one mailbox, so reset mail (`email__iexact` lookup in Django's
  reset form) goes to both — account-confusion risk.
Fix: run `validate_password`, cap length at 128 like the web forms, constrain
`role` to `employee|employer`, make `gender` required-or-defaulted, normalise
email (lowercase) and enforce case-insensitive uniqueness.

### M-03 · Deployment security settings are absent; DEBUG error pages leak
`jobs/settings.py` sets none of `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`,
`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_PROXY_SSL_HEADER`,
`CSRF_TRUSTED_ORIGINS` (grep: zero hits). `manage.py check --deploy` with
`DEBUG=False` (audit key) still reports **W004** (HSTS), **W008** (SSL redirect),
**W012** (session cookie), **W016** (CSRF cookie); with the local `.env` it also
reports **W018** (`DEBUG=True`). Live probe: `sessionid` cookie is `HttpOnly` +
`SameSite=Lax` but **no `Secure`** flag, 2-week `max-age`; `csrftoken` likewise
no `Secure` (and not HttpOnly — expected, the builder JS reads it); **no CSP
header** (relevant given H-01), no HSTS. Present and good: `X-Frame-Options:
DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`.
While `DEBUG=True` (current `.env`), error responses are Django technical pages:
the 500 probes below returned full tracebacks (`ValueError` + traceback in body),
and unknown paths return the technical 404 (URL-pattern listing). Fix per the
existing TODO P1 item: env-driven hardening block that turns on when
`DEBUG=False`; never demo with `DEBUG=True` off-loopback.

### M-04 · Malformed input → 500 on six endpoints (int()/int-field casts)
Unguarded conversions raise `ValueError`, returned as 500 (verified statuses):
`GET /en/search/?category=abc`, `GET /en/jobs/?category=abc`
(`jobsapp/views/home.py:61,80` — `category_id=<str>`), `POST /en/favorite/`
`job_id=abc` (`home.py:165`), `GET /en/employer/dashboard/all-applicants/?status=abc`
(`jobsapp/views/employer.py:197`), `GET /en/employee/my-applications?status=abc`
(`jobsapp/views/employee.py:30-32`), `GET /api/jobs/?company=abc`
(`jobsapp/api/views/common.py:32` — note `/api/search/?category=abc` is guarded
with `isdigit()` and correctly returns 200-empty). A 500 is also an error-log/
alerting nuisance and, under `DEBUG=True`, an info leak (M-03). Fix: validate
with `isdigit()`/try-except → empty result or 400, as the API search already does.

### M-05 · Public job API leaks employer profile/identity data to anonymous callers
`JobSerializer` (`jobsapp/api/serializers.py:61-77`) nests `UserSerializer`
(which excludes only password/permissions/staff/active/superuser/last-login).
**Verified:** anonymous `/api/jobs/` and `/api/search/` include per-job
`user.email`, `first_name`, `last_name`, `gender`, `skills`, `avatar`,
`date_joined`, `role`. Job posters' email addresses are therefore harvestable
without an account (spam/phishing). The same serialized user dict is embedded
in every JWT as the `user` claim (`accounts/api/custom_claims.py:13` — verified
by decoding an access token without any key; bearer tokens are routinely logged
and copied, so treat claims as public). Fix: a minimal public profile
representation (name/company only) for anonymous serializers and token claims.

### M-06 · Job data validation gaps (web/API)
Verified accepted: negative `salary`/`vacancy`/`salary_min`/`salary_max` via web
form **and** API; past `application_deadline` via API (201 — the web form's
`clean_application_deadline`, `jobsapp/forms.py:70-74`, correctly rejects it);
self-service `is_featured` (H-03). Code-inferred (same root cause, not separately
probed): `salary_min > salary_max` cross-check absent in both paths; web-only
max-6-tags rule (`forms.py:76-80`) has no API counterpart in `NewJobSerializer`.
Fix: `MinValueValidator(0)` (or positive) on salary/vacancy fields, a model/form
`clean()` for deadline + range order shared by both paths, tag-count validation
in the serializer.

---

## Low / info findings

- **L-01 API status-update semantics + missing mail.** `POST /api/employer/applicants/<id>/<code>/update/`:
  any code other than 1/2 silently becomes `3` (Rejected) — verified `99 → status 3, 200`.
  And unlike the web `SendResponseView`, it sends **no email** (verified: outbox delta 0;
  web path delta 1). Cross-employer use correctly 403, nonexistent 404.
  (`jobsapp/api/views/employer.py:94-118`.) Also known in TODO.
- **L-02 Public Swagger.** Three anonymous schema UIs (`/api/swagger`, `/api/docs/`,
  `/api/redoc/`, all `public=True, AllowAny` — `jobs/urls.py:15-25`,
  `jobsapp/api/urls.py:29-43`) expose the full API surface. Fine for a demo,
  gate or remove for anything real; three duplicates of one schema.
- **L-03 Unbounded list endpoints + N+1.** No default pagination in
  `REST_FRAMEWORK` and none set on tags/categories/employer-companies/
  applicants/dashboard/search/applied-jobs, so they return plain unpaginated lists
  (verified shape). Reference data (tags/categories) is low-risk; applicants/search
  are not. Web `SearchView` is also unpaginated (`jobsapp/views/home.py:46-62`).
  Dashboard serializer runs per-job queries (`get_job_tags`,
  `get_total_candidates`, `jobsapp/api/serializers.py:76-87`): verified **38 SQL
  queries for one employer's 12-job dashboard**.
- **L-04 `.env` file permissions + Docker context.** `.env` is mode `0664`
  (group/world-readable on a multi-user laptop) and contains a real SMTP password
  (value never inspected here beyond presence). It is gitignored and untracked
  (verified), but `.dockerignore` contains only `.git`, so `COPY . .` in both
  Dockerfiles would bake `.env` and `db.sqlite3` into an image. Fix: `chmod 600`,
  proper `.dockerignore` (`.env`, `db.sqlite3`, `venv/`).
- **L-05 Deployment artifacts still broken (pre-known, re-verified).** Both
  Dockerfiles `cp .env.dev.sample .env` — the sample does not exist (build fails);
  `Dockerfile:22` sets `ENV DEBUG=1`; `Dockerfile.prod` installs pango/cairo for the
  removed WeasyPrint and runs `collectstatic` at build without a key;
  `docker-compose.prod.yml`/`Procfile` invoke `gunicorn`, which is not in
  `requirements.txt` (only named in a comment); `entrypoint.prod.sh` is fully
  commented out. Already the TODO P1 "one working deploy path" item — still open.
- **L-06 Avatar upload unreachable from the rendered profile forms.** Server-side
  handling is correct (direct multipart: SVG/fake-PNG rejected, valid PNG accepted,
  >2 MB rejected — web and API). But neither profile template sets
  `enctype="multipart/form-data"` (`templates/jobs/employer/edit-profile.html:38`,
  `templates/jobs/employee/edit-profile.html:33`; the company forms do set it), so
  a browser never sends the file. Small feature break; one attribute each.
- **L-07 Sitemap/health/robots/favicon/error pages.** `/healthz`, `/robots.txt`,
  `/favicon.ico` → 404; no branded `404.html`/`500.html` (templates absent);
  `/sitemap.xml/` serves the `example.com` sites-framework domain (8 `<loc>`s) and
  lists the POST-only `/favorite/` route (GET → 405). `/sitemap.xml` (no slash)
  301s correctly. All already in TODO P1.
- **L-08 Role model loose ends.** `User.role` is a free `CharField` with no
  `choices`/DB constraint (`accounts/models.py:20-22`); `create_superuser` leaves
  `role=""`, so a superuser is neither employee nor employer for the decorators
  (admin still works). Favorite toggling has no employee-role check (verified:
  employer favorite → 200 `added`; the endpoint is presented as a job-seeker
  feature) and `Favorite` has no `(user, job)` unique constraint
  (`jobsapp/models.py:174-181`) — the soft-toggle logic keeps one row in normal
  use (verified add/remove/re-add = 1 row) but races could duplicate.
  Consistency, not exposure: resume `load-template` accepts any logged-in role
  (verified employer 200) while create is employee-only; the templates *list*
  page is anonymous-200 (looks intentional as a marketing page);
  `UserResumeListView` lacks the employee mixin its siblings have. All accesses
  remain ownership-scoped.
- **L-09 Social-login API is dead and buggy — remove with the rest of social-auth.**
  No provider keys configured. Bogus provider → clean 400 (verified). Provider
  `twitter` → **500 `UnboundLocalError: access_token`** (verified;
  `accounts/api/views.py:59-61` only binds `access_token` for OAuth2 backends, then
  uses it unconditionally; line 83 also tokens the stale `user` variable).
  The pipeline (`accounts/pipeline.py:1-3`) forces `role="employee"` on every
  social login, including an existing employer account. Endpoint is `AllowAny`
  and unthrottled. Removal already in TODO P1/P2.
- **L-10 Enumeration leftovers (mostly good).** Web login: generic "Wrong email or
  password." for both unknown email and wrong password (verified) — the
  `is_active` branch in `accounts/forms.py:128-129` is dead code because
  `authenticate()` returns `None` for inactive users first; observed behaviour is
  the safe generic message. Password-reset *responses* are generic (302 either
  way, verified) though mail only goes to real accounts (correct). Remaining leak:
  registration (web form error and API 400) confirms "email already exists"
  (verified both). Accepted risk in most apps; noted for completeness.
  Two code-level notes: password-reset links are built from the request Host
  (`accounts/views.py:146`, deliberate; `ALLOWED_HOSTS` restricts it — keep it
  loopback-only/real-domain in prod, and add `SECURE_PROXY_SSL_HEADER` behind a
  proxy or links downgrade to http); the custom DRF error handler puts
  `str(exc)` into `message` for non-validation errors
  (`jobsapp/api/custom_exception.py:35`) — messy (a stringified dict was observed
  for blacklisted tokens), low info-leak.

---

## Verified-good controls (probed, no defect found)

- **Ownership/IDOR (web):** cross-employer job edit, company edit, per-job
  applicants, applied-applicant view → 404; cross-user resume builder/load/update/
  PDF → 404; send-response/mark-filled on others' objects → 404/403 as appropriate.
  Own-object access 200 throughout.
- **Role gates:** employee → employer dashboard/analytics/applicants 403;
  employer → resume create 403; anonymous → protected pages 302-to-login, API 401;
  employee JWT → employer API 403. API employer lists are correctly own-scoped
  (applicant of another employer's job absent; company PUT other → 404; job create
  with other's company → 400; status update on other's applicant → 403).
- **CSRF & method safety:** no `csrf_exempt` anywhere in code; template scan found
  no POST form without `csrf_token`; enforced-checks client: favorite POST without
  token → 403, with token → 200. Logout GET → 405 (POST works, session cleared);
  favorite/mark-filled/resume-update GET → 405; apply GET → 405.
- **Open redirects:** login `?next=https://evil…` and `//evil…` → `/` (internal
  next preserved); `/i18n/setlang/` external next → `/`. (`accounts/views.py:91-98`,
  `url_has_allowed_host_and_scheme`.)
- **Mass-assignment (web):** register with `role/is_staff/is_superuser` tampering →
  forced employee role, flags false; weak/common password rejected (web);
  profile-update role tamper ignored. API: `is_staff` tamper ignored on register
  and profile; profile email-takeover → 400 unique.
- **JWT:** access+refresh 1 day each, rotation on, blacklist after rotation —
  verified old-refresh reuse → 401 "Token is blacklisted", access-as-refresh →
  401, wrong-key forgery → 401 (and known-key forgery → 200, C-01).
- **Uploads/media:** SVG and fake-PNG rejected on avatar/company-logo/profile via
  web and API; valid PNG accepted; >2 MB avatar rejected; resume-save JSON
  validated (bad JSON 400, >2 MB content 400); PDF export own-only, valid
  `%PDF-1.4`, filename sanitised into the header. Media path traversal
  (`/media/../.env`, encoded, `../db.sqlite3`) → 400, nothing leaked.
- **Auth/session basics:** `sessionid` HttpOnly + SameSite=Lax; Django password
  validators on web forms (min length 8 + similarity/common/numeric,
  `jobs/settings.py:104-109`); admin redirects non-staff to login, staff 200.
- **Code hygiene greps:** no raw SQL (`raw(`/`extra(`/`cursor.execute`), no
  `eval/exec/pickle/subprocess/os.system`, no second `|safe` besides H-01;
  ORM-parameterised queries throughout; sitemap no-slash 301.
- **Dependencies:** `pip-audit` clean for `requirements.txt` and for the full
  installed venv freeze (Django 6.1.4, DRF 3.18.3, SimpleJWT 5.5.1, Pillow 13.0.0…).

## Feature coverage notes (beyond security)

Covered end-to-end by probe or suite: register (both roles, web+API), login/logout,
password reset/change flows, profile update, company CRUD, job CRUD, search/filter,
apply (incl. duplicate rejection — API 400 verified, web guard in code), favorites
toggle cycle, skill-match ranking, analytics counts, status-response email (web),
resume builder save/load/own-PDF, categories/tags/public company & job APIs,
pagination on the two public viewsets, sitemap, i18n prefixing.

Gaps found (feature-level, in addition to F-01/L-06):
- No delete anywhere (account, job, company, resume) and no duplicate/reopen —
  absence verified against the full route inventory (196 leaf patterns dumped).
- No email verification step (accounts are active immediately), no cover-letter
  field at apply time (`Applicant.comment` exists in the model but neither apply
  form exposes it), no résumé attached to an `Applicant` (no FK) — employer-side
  evaluation limits already noted in the parallel employer review.
- Public category counts/trending (`jobsapp/views/home.py:29-38`) count by
  `filled=False` and calendar month (any year) — same root cause as H-04.

## Suggested fix order

1. **C-01** real `SECRET_KEY` everywhere it leaves the laptop; refuse fallback off-loopback.
2. **H-01** remove `|safe|linebreaks` on `culture_benefits`.
3. **H-02** `role` read-only in `UserSerializer`.
4. **F-01** fix resume-create redirect names + add POST-create test; validate active template.
5. **H-04** one "live job" scope for all public querysets; liveness checks in both apply paths.
6. **H-03** scope `CreateJobForm` company queryset to the user; exclude `filled`/`is_featured`.
7. **M-01/M-02** throttling + API registration hardening (validators, length cap, role enum, email normalisation).
8. **M-03/M-04** deploy security block (`SECURE_*` when `DEBUG=False`), validate malformed int params.
9. **M-05/M-06, L-01…L-10** serializer data minimisation, form/serializer validation parity, pagination, `.env`/`dockerignore`, single deploy path, sitemap/health/error pages, remove social-login surface.

*Method artefacts to not mistake for findings: the probe ran with the test
settings (`MD5PasswordHasher`, locmem mail, `testserver` host, temp media root) —
those are `settings.TESTING` behaviours, not production configuration. Production
hashing defaults to PBKDF2 and mail to the `.env` backend.*
