# TODO

The one list of work left. Read `AGENTS.md` first. Rules: add every new item here (nothing lives only in chat); when an
item is finished, delete it from "Next" and add one line to "Done" with the commit hash (keep Done to about 15 lines,
git has the rest); if it changes structure, tokens or behaviour, update `docs/ARCHITECTURE.md` / `docs/DESIGN.md` in the
same commit.

**Goal of the hand-over:** the app is completely functional and *presented as deployment-ready* (it stays a demo that
runs on Windows 10). Order of work: P0 blockers, then P1, then the documents (they quote the final app), then P2.
Sorted 2026-12-11 from the four reviews in `docs/BACKEND-TEST-REPORT-2026-12-11.md`,
`docs/FRONTEND-TEST-REPORT-2026-12-11.md`, `docs/JOB-SEEKER-REVIEW.md` and `docs/EMPLOYER-REVIEW.md`.

## P0: blockers for "completely functional" and security

Do these first, one small commit each with a regression test. All were verified live by at least two of the reviews.

- [x] **Security bundle:** drop `|safe` on `culture_benefits` (`templates/jobs/company/detail.html:61`, stored XSS —
      any employer can store script that runs for anonymous visitors); make `role` read-only in `UserSerializer`
      (`accounts/api/serializers.py:14` excludes staff flags but not `role`, so an employee JWT can
      `PUT /api/employee/profile/ {"role": "employer"}` and pass every employer gate); scope `CreateJobForm`'s
      company queryset to the signed-in user (pass `user=` from `JobCreateView`/`JobUpdateView` in
      `jobsapp/views/employer.py` — today an employer can post under, or re-point a job at, another employer's
      company) and exclude `filled`/`is_featured` from the web form and the API `NewJobSerializer` (both
      self-service today; the API company-ownership check itself is already correct).
- [x] **Live-job scope everywhere:** drafts, closed, filled and expired jobs are public and apply-able today
      (`jobsapp/manager.py:8-9` `unfilled()` filters only `filled=False`). One `live()` scope — published, not
      filled, deadline in the future — for home, job list, search, company page, detail, public API, sitemap and
      the home/category counts (including trending — live jobs posted this calendar month/year, not the current
      `filled=False` + month-number-only filter); detail pages 404 for non-live jobs to non-owners; both apply paths (web + API)
      reject non-live jobs and derive the job from the URL, not the POSTed `job` field (the web view currently
      trusts the body). Owner-only views (dashboard, edit, applicants, analytics) keep seeing all own jobs.
      Regression tests: draft invisible to guests, apply to draft/closed/expired/filled rejected web and API.
- [x] **Resume create via UI is a 500:** `resume_cv/views.py:53,55` reverse `resume_cv:builder` /
      `resume_cv:templates`, a namespace that is not registered (the resume URLs live under `jobs:` in
      `jobsapp/urls.py`), so submitting the templates-page form raises `NoReverseMatch` — and on the valid branch
      the resume row is saved first, then the page crashes. Point both branches at `jobs:employee-resume-builder` /
      `jobs:employee-resume-templates`, validate `template.active=True` server-side, and add a POST test for
      `ResumeCVCreateView` (none of the 172 tests cover it).
- [x] **Job edit wipes hidden fields and cannot remove skills:** `responsibilities`, `requirements`,
      `salary_min/max` are `CreateJobForm` fields but have no inputs in the create/update templates, so every
      browser edit blanks them (any job created via API or seed loses them on first UI edit); and
      `CreateJobForm.save()` only ever adds tags, so required skills can never be removed or cleared. Render the
      four fields in both templates and remove skills with `save_m2m`/clear-then-set in the views. Decide the one
      primary salary display first: detail currently prefers the single `salary` figure over the range
      (`templates/jobs/details.html:57-64`), company pages ignore the range and render decimals — recommended:
      show the range when either bound is set, else the single figure, formatted without decimals.
- [x] **Malformed input must not 500 (six endpoints):** `search/?category=abc`, `jobs/?category=abc` (bare
      `category_id=<str>`), `POST favorite/ job_id=abc`, employer `all-applicants/?status=abc`, seeker
      `my-applications?status=abc` (unguarded `int()`), and API `jobs/?company=abc`. One shared guarded-int
      helper: empty result on web pages, 400 on the API, matching the API search endpoint that already checks
      `isdigit()`. Add a test per endpoint.
- [x] **Profile photo upload never sends (both forms):** neither `templates/jobs/employee/edit-profile.html` nor
      `templates/jobs/employer/edit-profile.html` sets `enctype="multipart/form-data"`, so the avatar file never
      reaches the server (server-side validation is correct). Add the attribute to both, remove the stray `value`
      on the file input, and fix the employer form's avatar label, which says "Company logo" on a user account.
- [x] **Duplicate apply shows two contradictory messages:** `ApplyJobView.post` adds "Successfully applied" before
      `form_valid()` checks for a duplicate, so a second apply shows both success and "already applied"
      (`jobsapp/views/home.py:128-148`). Check first, message once. (Fold into the live-job apply fix above.)

## P1: presented as deployment-ready

### Security settings, secrets and the one deploy path

- [x] **Security settings block (env driven, on when `DEBUG=False`):** `SECURE_SSL_REDIRECT`, HSTS, secure session and
      CSRF cookies, `SECURE_PROXY_SSL_HEADER`, `CSRF_TRUSTED_ORIGINS`; target a clean `manage.py check --deploy`
      (today: W004/W008/W012/W016/W018). Decide CSP explicitly: a strict CSP would break the inline scripts/styles,
      so report-only or defer — do not ship a strict one blindly. Never demo with `DEBUG=True` off-loopback
      (technical error pages leak tracebacks).
- [x] **Real `SECRET_KEY` everywhere it leaves the laptop:** the untracked `.env` has an empty key, so the committed
      dev fallback (`jobs/settings.py:27`) signs this instance and anyone with the repo can forge JWTs for any user.
      Set a real key in `.env`, refuse the fallback when `ALLOWED_HOSTS` is not loopback-only, `chmod 600 .env`
      (now group-readable, and it holds a real SMTP password), and fix `.dockerignore` (only `.git` today, so
      `COPY . .` would bake `.env` and `db.sqlite3` into an image): exclude `.env`, `db.sqlite3`, `venv/`.
- [x] **One working deploy path.** Dockerfile and Dockerfile.prod run `cp .env.dev.sample .env` (file missing) so builds
      fail; Dockerfile sets `ENV DEBUG=1`; Dockerfile.prod installs pango/cairo for WeasyPrint and runs
      `collectstatic` at build without a key; docker-compose.yml starts prometheus/grafana/node-exporter
      the app does not use; entrypoint.prod.sh is commented out; Procfile and prod compose use gunicorn which is not in
      requirements.txt; `runtime.txt` is now python-3.12.3 and the CI workflow uses Python 3.12 (Django 6.1.4, upgraded
      2026-12-11). Decide one path (suggest: Dockerfile + gunicorn + WhiteNoise + entrypoint with `migrate` and
      `collectstatic`; keep waitress/`run.bat` for Windows), fix or delete the rest, check
      `.github/workflows/pythonapp.yml` against the lean requirements (its `black` step is not in requirements.txt),
      then actually build and run it once.
- [x] `docs/DEPLOY-FREE.md` dry-run locally (fresh copy: migrate, collectstatic DEBUG=False, createsuperuser, runserver 200s + WhiteNoise static + healthz); PythonAnywhere account itself not tested (see TOTEST.md). Media mapping documented in the doc; SSL-redirect and mail.E001 notes added.
      (the EMAIL_* variables are now in `.env.sample`).
- [x] **Branded `404.html` and `500.html`** (+ handler tests), `/robots.txt` (with `Sitemap:`), root `/favicon.ico`,
      `/healthz` (200, no login).
- [x] **Sitemap:** Site domain is `example.com`; set it in `setup_demo`, list only real public pages (not the
      POST-only `/favorite/` route it lists today), live jobs only, serve at `/sitemap.xml`.
- [x] **Meta/SEO:** per-page `<title>`, description (translated), `og:title/description/url/type`, absolute `og:image`.
- [x] **Remove the social-auth leftovers** (backends in settings.py, pipeline, `social-auth/` URL, `social-auth-*` in
      requirements) so "no social login" is true; delete LinkedIn/Facebook URL fields (models.py:69-70, serializers) or
      keep deliberately. Include the social-login API endpoint: it is dead (no provider keys), the `twitter` provider
      500s with `UnboundLocalError` (`accounts/api/views.py`), it is `AllowAny` and unthrottled, and the pipeline forces
      `role="employee"` even on existing employer accounts.
- [x] Decide on the demo seed: demo DB migrated and reseeded locally 2026-12-11; `.env` stays untracked (chmod 600, real key set locally). rebuild `db.sqlite3` with `setup_demo` before hand-over; it holds demo users with a public
      password (README.md:30); keep `.env` untracked.

### API and validation hardening

- [x] **API registration hardening:** `UserCreateSerializer` (`accounts/api/serializers.py:17-44`) never calls
      `validate_password` (password `"123"` and a 5,004-character password both register — cap at 128 like the web
      forms, which also removes an attacker-controlled PBKDF2 length lever); missing `gender` 500s on
      `validated_data["gender"]` KeyError — make it required-or-defaulted; arbitrary `role` strings are stored
      (`"superadmin"` → 201) — add `choices` (`employee|employer`) on `User.role` with a migration and give
      `create_superuser` a sane role (today `""`, so a superuser is neither employee nor employer); normalise email
      to lowercase with case-insensitive uniqueness (case-variant duplicates both register today and share one
      mailbox for reset mail). Same loose ends: favourite toggle needs the employee-role check (an employer can
      favourite today) and a `(user, job)` unique constraint on `Favorite` — dedupe any raced rows in the migration.
- [x] **Throttling:** no throttling, lockout or CAPTCHA anywhere today (verified: unlimited wrong-password logins web
      and API, unlimited reset mails). Add DRF throttle classes/rates scoped to login, register and password-reset,
      plus a cache-counter limit on web login/reset. No CAPTCHA: it needs an external service and the app must run
      offline. Note multi-process counters need the shared cache, not locmem, if ever deployed that way.
- [x] **Public API data minimisation:** anonymous `JobSerializer` nests the full `UserSerializer`, so employer email,
      gender, skills, avatar and `date_joined` are harvestable without an account; the same dict is embedded in every
      JWT as the `user` claim (`accounts/api/custom_claims.py:13`, and bearer tokens get logged/copied, so treat claims
      as public). Add a minimal public profile serializer (name/company only) for anonymous job responses and token
      claims; keep full user data only on authenticated own/applicant endpoints.
- [x] **Validation parity web/API:** negative `salary`/`vacancy`/`salary_min`/`salary_max` are accepted via both paths,
      a past `application_deadline` is accepted via the API, and the web-only max-6-tags rule has no API counterpart.
      Add `MinValueValidator(0)`, a shared deadline + `salary_min <= salary_max` check used by both the form and the
      serializer, and the tag cap in `NewJobSerializer`.
- [x] **Pagination, N+1 and API status semantics:** no default DRF pagination and none on tags/categories/companies/
      applicants/dashboard/search/applied-jobs (unbounded lists), the web `SearchView` sets no `paginate_by`, and the
      dashboard serializer runs per-job queries (38 SQL queries for one 12-job dashboard; the web dashboard template
      likewise counts applicants per row) — add pagination, paginate search, annotate applicant counts (API and web
      alike) and prefetch tags/company on dashboard and search querysets. `POST /api/employer/applicants/<id>/<code>/update/` maps any code other
      than 1/2 to rejected — unknown codes must 400 — and sends no email (parity with the web path is in the email item
      below). Gate the three public Swagger UIs (`/api/swagger`, `/api/docs/`, `/api/redoc/`) to staff/DEBUG or keep one.
- [x] **Keep the frontend E2E journeys as repo tests:** the 121-check read-only scripts live in `/tmp/opencode/`
      (`sondhan_e2e.py`, `sondhan_e2e_addendum.py`); convert the key journeys (resume-create POST, draft visibility,
      job-edit field wipes, `?status=abc`, full candidate and employer loops) into `tests/` with each fix, so the
      172-test suite covers what the reviews probed.

### Bilingual (English + Bangla) must be real

All four reviews re-confirm: home/login/base chrome are translated; everything else, including both dashboards, is
English only, which is the single biggest seeker/employer complaint after the P0 bugs.

- [x] **26 templates are English-only.** Add `{% trans %}`/`{% blocktrans %}` and Bangla `.po` entries, then compile:
      `about_us.html`; `accounts/employee|employer/register.html`; `jobs/jobs.html`, `details.html`, `search.html`,
      `create.html`, `update.html`; `jobs/company/` (list, detail, featured, create, update); `jobs/employee/`
      (edit-profile, favorites, my-applications); `jobs/employer/` (dashboard, analytics, all-applicants, applicants,
      applied-applicant-view, edit-profile); `resumes/` (builder, templates, user_resumes). Also `home.html:636-638`
      hard-coded "Part time" / "Internship" badges and the "Start Your Journey With Us" block.
- [x] **Python strings use no gettext at all:** model choices (jobsapp/models.py:13-50: Full time, Remote, Entry level,
      Per month...), form labels and errors (accounts/forms.py:19-160, jobsapp/forms.py:14-144), flash messages
      (jobsapp/views/company.py:75,98; home.py:127,145; employer.py:170,261-267; accounts/views.py:111), empty labels
      "Select a company/category", status option text in all-applicants.html:29, the meta description. Wrap with
      `gettext_lazy`, run `makemessages -l bn`, translate, `compilemessages`.
- [x] Bangla check on every page (line-height, no clipped text, fonts) and extend `tests/test_bangla.py` to render each
      `/bn/...` page and assert one Bangla string.

### The core hiring loop: apply, evaluate, respond

The demo loop works but is hollow: an employer cannot see a CV, a cover letter or a phone number, and is never told
when someone applies. This is the feature heart of the hand-over.

- [x] **Real apply flow, both sides.** Seeker: cover note, choose a built resume or upload a PDF, quick preview,
      confirmation screen. Employer: the chosen resume, cover text and phone visible on the applicant page (today it
      always says "Resume file not attached"). Design first: `Applicant.comment` is the *employer's response* field
      today (`ApplicantResponseForm`), so the cover note needs a new field (e.g. `cover_letter`), a nullable resume FK
      on `Applicant`, and phone on the user profile (see the profile item below) — do not reuse `comment`. Also from
      this bundle: withdraw an application from My applications (row kept, marked withdrawn; needs a withdrawn status —
      agree it with the pipeline item), show the employer's comment inside My applications (today it is email-only),
      and send the application-submitted email to the seeker.
- [x] **Employer is told about new applications:** wire the designed `new_application` / `application_submitted` emails
      (templates exist, unwired — see `docs/ARCHITECTURE.md` section 7) and show a new-applications count/marker on the
      employer dashboard. `ApplyJobView.form_valid` currently saves and stops.
- [x] **Wire the remaining email templates** (`templates/emails/`; password reset and password-changed confirmation are
      wired since 2026-12-11): add `.txt` counterparts for verify, application submitted/new, status, job filled and
      deadline reminder, switch `jobsapp/notifications.py` to multipart `EmailMultiAlternatives` rendering, send the
      same status email from the REST status endpoint (`jobsapp/api/views/employer.py:94-118`), add the
      application-submitted + new-application notifications above, build the email-verification flow, then delete the
      `email-preview/` renders. Also fix the swallowed failure: if the candidate email fails, the web path still shows
      "Response was successfully sent" (`jobsapp/notifications.py:30-32`) — surface the failure to the employer.
- [x] **Pipeline stops being one-way:** today statuses are only pending/accepted/rejected (hard-coded integers,
      `jobsapp/models.py:155-171`), the applicant page locks the decision after responding, and there is no way back.
      Agree the stage set first (shortlisted / interview / offer / hired, plus withdrawn for the seeker side — consider
      text choices over magic integers), then: reversible decisions from the UI, internal notes kept separate from the
      message sent to the candidate, interview date/place/link fields, a `status_changed_at` so the seeker timeline
      (applied → … → current stage) can show dates, and the seeker-side timeline on My applications. Invalid API status
      codes 400 instead of defaulting to rejected (in the API hardening item above).

### Search, matching and profiles

"Skill-first hiring" is currently employer-only and the home search promises more than it does. This section makes the
tagline true on both sides; if time runs out, the cheap honest fallback is to reword the hero placeholder and the
match-score claim — but building is recommended, the engine already exists.

- [x] **Search that matches its promise:** the hero placeholder says "Job title, keyword, company" but `SearchView`
      matches title only (`position=seo/python/Demo` all return zero cards), and company search matches industry only,
      not the company name. Search title, company name, skills/tags and description on both; add simple autocomplete
      suggestions (JSON endpoint over the small Tag/Company tables); paginate search results; keep *all* filters
      (including category — today the jobs-list pagination drops it and search pagination drops category) through
      paging, with an active-filter summary, a Clear all control, and a non-text-only empty state (clear-search /
      browse-all actions). List cards should also show salary and deadline, the two facts seekers triage by.
- [x] **Advanced filters and sorting:** type, workplace, experience level, salary minimum, posted within N days,
      closing soon, skill tags; sort by newest, deadline nearest, salary highest. The `Job` model already stores every
      one of these fields — only the form and querysets are missing. Items must survive pagination (above).
- [x] **Seeker sees the skill match:** show match percent plus matched/missing skills on job cards and the detail page
      (the engine in `jobsapp/matching.py` exists; only employers see it today), add a "Recommended for you" row on home
      for signed-in seekers, and replace the free-text comma skills field with tag-chip suggestions from the Tag list
      (matching is exact after lowercasing, so `react.js`/`pythn` silently score 0; keep free text as fallback).
- [x] **Profile too thin to hire from:** add phone, location, one-line headline, summary, experience and education
      entries, and profile/portfolio links, plus a completeness prompt (phone is also needed by the apply item above;
      today the builder does not feed the profile and applications do not carry it). Onboarding: after registration land
      on a three-step setup — skills, build/upload a resume, job preferences (type, workplace, location, feeding the P2
      alerts) — honouring any `?next=`, which the register view currently discards, instead of home with an empty
      profile that silently scores 0 on matching until the seeker finds the profile page. Gender is required at signup with male/female only and then displayed to employers — add a
      prefer-not-to-say option, and reconsider showing gender on the applicant page at decision time (recommend hiding it).

### Employer operations polish

- [x] **Employer small breakages, remaining:** all-applicants skills read the nonexistent `user.profile.tags` relation
      so the block renders nothing (the real source is the `User.skills` string — split and render it), and every
      applicant shows the same uploaded-by-nobody avatar (use the initials fallback); all-applicants is unpaginated in
      practice (no `paginate_by` — covered by the pagination item, keep the filter working); salary input is prefilled
      with `0` (clear it — the create template hints "minimum 1000" while an untouched form posts the prefilled 0 —
      and see the salary decision in P0); the company form omits `tagline`, `headquarters`,
      `cover_image` and the social URLs that the model and public page have — add them to `CompanyForm` and both
      templates, render the `Company.is_verified` badge seeker-facing, show open-job counts on company cards and
      salary + deadline for each open position on the company page (range-aware, per P0), and explain
      `is_verified`/`featured` as admin-granted (help text), since employers currently cannot tell how they are earned.
      Signed-in employer sees neither an apply button nor "Sign in to apply" on a job page — show a short "signed in as
      an employer" line (or hide the apply aside entirely). Home "Apply Now" cards link to the detail page — relabel
      "View job"; "1 open jobs" needs pluralisation, and the home stat can read "0 New This Month" on demo data —
      seed recent jobs or suppress the stat at zero so it does not look untested.
- [x] **Job lifecycle controls in the dashboard:** publish, close, reopen, duplicate (repost with the same details,
      fresh deadline), delete — for jobs, and delete for companies (no delete route exists anywhere today). All
      POST + CSRF, owner-only, with confirmation; mark-filled gets a confirmation and an undo (it currently has
      neither, and records no count of openings filled). Auto-close at the deadline is the P0 live-job scope.
      Closing a job must stop requiring a hunt through the edit form's status dropdown.
- [x] **Posting quality of life:** an inline create-company path from the job form (today no company = unfillable form
      and a detour through Dashboard → Create company → new job form; at minimum a prominent create-company CTA when the
      employer has no companies, returning to the job form); employer registration currently stores the company name/
      address in the first/last name fields (`accounts/forms.py:80-81`) and creates no `Company` — either create the
      `Company` at registration or drop those fields; make the job `website` (external apply URL) settable in the form
      (excluded today, yet the public page renders "Apply link" when set) and decide external-vs-internal apply display
      so there are not two competing, ambiguously labelled applies; "Save and publish" submit label even for Draft —
      make it match the chosen status (a real "Save draft" button); editing a job whose deadline has passed fails
      validation even to fix a typo — allow the unchanged past deadline on edit, require a future date only when changed
      or (re)published; optional preview of the public listing before publishing.

### UI polish (see `docs/DESIGN.md`), including mobile

- [x] **Register pages:** the Candidate / Employer switch is at the bottom; move it to the top as a two-option toggle
      (current role highlighted, links to the other page), translated for Bangla.
- [x] One status pill class: green published, saffron pending, grey closed (dashboard "Published" is grey; home.html
      uses Bootstrap `badge-*`).
- [x] Sentence-case titles and form labels ("First Name", "Confirm Password", "Company Name", "Applicants").
- [x] Visible labels on the filter inputs (`jobs.html:24-40`, `search.html`, and the home hero inputs, which have
      placeholders only) and `label for` pairs on employer forms.
- [x] Screenshot-check pages not yet viewed after the design pass: analytics, resume pages, my applications, company
      create/edit, employer profile; Bangla for all pages except home.
- [x] Move the inline `<style>` blocks (home.html ~770 lines, jobs/employer/applicants.html, resumes/builder.html) and
      the 9 `style=""` attributes into `custom.css` or page CSS.
- [x] **Mobile employer tables scroll sideways:** dashboard (640px companies, 717px jobs) and analytics (640px) tables
      hide Actions and the pending/accepted/rejected counts inside a 356px card at 390px; ghost buttons measure 36px
      (target is 44px); the all-applicants Filter button does not stretch to the field width on mobile. Stack tables
      into cards under 768px (title and status first, actions pinned visible) or drop
      low-priority columns; keep the Actions column reachable without horizontal scrolling.
- [x] **Mobile seeker fixes:** sticky apply bar on job detail (apply currently sits below the full description, and the
      form is duplicated in main column and aside); 44px favourite star box (now about 19px, hover-tooltip only, no
      `aria-pressed`); footer link padding (23px rows) and in-text links such as "Learn More" (~19px) get vertical
      padding, pagination goes from 40px to the 44px standard; employee tabs as a horizontally scrollable chip row instead of
      four stacked full-width rows (~150px of chrome); remove `user-scalable=no, maximum-scale=1.0` from the builder
      viewport. The builder hard-blocks at ≤768px ("doesn't work on mobile") — replace the dead end with a phone-usable
      path (read-only preview + PDF download at minimum; a full mobile editor is P2 below).
- [x] **Footer email icon alignment:** in the footer's Contact column the envelope icon and the
      `support@sondhan.test` text are not centred on the same line
      (`templates/base.html:275-276`, `.site-footer__links` in `static/css/custom.css`). Centre the icon and the
      email text vertically with each other (and keep the row's accent point aligned), then screenshot-check
      desktop and mobile widths.
- [x] **Hide the navbar on scroll down, reveal it on scroll up:** the header (`.site-header`,
      `templates/base.html:46-47`, `static/css/custom.css:110-114`) is sticky today. While the user scrolls
      down past the bar, slide it out of view; as soon as they scroll up, bring it back. Keep it visible at
      the top of the page, never hide it while the mobile menu or a dropdown is open or keyboard focus is
      inside it, and use a small scroll threshold so minor trackpad movement does not flicker it. The hide
      must not shift page content (transform, not layout change). Check desktop and mobile widths.
- [x] **Style the contact page's "Send message" button:** it renders unstyled
      (`templates/contact.html:12`, `jobs-btn jobs-btn--primary`). Likely cause: the `.jobs-btn` styles live in
      `static/css/jobs-browse.css:93-134`, which this template never loads (the jobs/search/detail pages do, via
      `{% block styles %}`). Load that stylesheet here or move the shared button styles so the button matches the
      other primary buttons (44px minimum height, `--sd-*` tokens, visible focus), and screenshot-check it.
- [x] **Add a subject field to the contact form:** the mail subject is hard-coded today
      (`jobsapp/views/home.py:341`, `f"Sondhan contact from {name}"`) and the form has only name, email and
      message (`templates/contact.html:9-11`). Add a required, translated Subject input (with a Bangla `.po`
      entry, like the rest of the form), read it in `contact_view`, require it with the other fields, and use
      it as the sent email's subject (keeping the sender's name in the subject or body so support can still
      tell who wrote). Add a POST test that the subject reaches the outgoing mail.
- [x] **Validate the contact form properly and stop bots:** validation today is only "non-empty"
      (`jobsapp/views/home.py:335-338`) — any string passes as an email, lengths are unlimited, and submissions
      are unlimited, so the form is a spam/relay surface. Replace the manual `request.POST` reads with a
      Django form (real `EmailField`, length caps on name/subject/message, line breaks stripped from
      name/subject/email so no header injection), add an invisible honeypot field plus a per-IP submission
      limit reusing the cache throttle in `accounts/views.py:38-45`, and silently drop honeypot submissions
      instead of confirming anything. No external CAPTCHA: the app must run offline (AGENTS.md rule 7) —
      honeypot + rate limit is the offline answer, same reasoning as the login throttling item. Tests: valid
      mail sends, bad email and over-long fields are rejected with the typed values kept, honeypot-filled and
      rate-limited posts send nothing.
- [x] **Restyle the FAQ page properly, ending with a "still have questions" section:** today it is a bare
      sequence of `<h2>`/`<p>` pairs with a plain text link at the end (`templates/faq.html:5-12`), and it
      loads none of the `.jobs-page` styles (`static/css/jobs-browse.css`), so even the shell is unstyled.
      Rebuild it for a better reading experience: a clear heading/intro hierarchy, each question as an
      accessible expand/collapse item (real button headers with `aria-expanded`, a rotating chevron,
      keyboard-operable, answers still reachable without JavaScript — e.g. `<details>`), spacing and cards
      from the `--sd-*` tokens in `custom.css`, and a layout that works at mobile widths. Close the page with
      its own section: a sentence-case heading asking whether they have more questions (e.g. "Still have
      questions?") with one short supporting line, then the Contact us link as a primary green button
      (`jobs-btn jobs-btn--primary`, with the stylesheet loaded so it actually renders) instead of today's
      plain text link. New strings translated with Bangla `.po` entries; screenshot-check desktop, mobile
      and Bangla widths.
- [x] **Fix the leaked Django tag on the About page and write fuller organisation copy:** the mission
      paragraph renders as a literal `{% trans "..." %}` on the page — verified 2026-12-11 on both
      `/en/about-us/` and `/bn/about-us/`; the tag is split across two lines (`templates/about_us.html:23-24`),
      which breaks it. Put the string on one line, and wrap the hard-coded English title block
      (`about_us.html:4-6`) in `{% trans %}` too (it shows "About Us" on the Bangla page today). Add a
      regression test that renders the page in both languages and asserts no `{%`/`{{` appears in the
      output. Then elaborate the copy so Sondhan reads like a real organisation — who we are and why we
      exist, what candidates get, what employers get, and how the skill matching works — instead of today's
      three short paragraphs and four bullets (`about_us.html:17-52`). Keep every claim true to what is
      built (AGENTS.md rule 10): no invented history, headcounts or statistics; if numbers are shown, take
      them live from the database (open jobs, companies). All new strings translated with Bangla `.po`
      entries and the `.mo` recompiled; screenshot-check desktop, mobile and Bangla widths.
- [x] **Put the footer logo icon and wordmark on the same line:** in the footer brand block the logo mark
      and the "Sondhan" wordmark do not sit on one line (`templates/base.html:244-247`,
      `.site-footer__mark` in `static/css/custom.css:955-970`). The rule already declares
      `display: inline-flex; align-items: center`, so check the rendered page to find why that is not taking
      effect (cascade, wrapping, or a stale stylesheet) and fix it — icon and wordmark on one line,
      vertically centred on each other. Verify in the rendered footer at desktop and mobile widths, in
      English and Bangla; do it together with the footer email-icon alignment item above if convenient.
- [x] **Bug — employers see "My resumes" and get a forbidden page: review and fix.** Signed in as an
      employer, the resume templates page shows a "My resumes" button that leads to a 403. Verified
      2026-12-11 with the demo employer: templates page 200 with the button present, its target 403,
      while an employee gets 200. Cause: the button is gated only on `user.is_authenticated`
      (`templates/resumes/templates.html:27-31`), unlike the employee tabs directly above it
      (`templates.html:19-21`, gated on `role == 'employee'`), and the target `UserResumeListView`
      (`resume_cv/views.py:137`) sits behind `EmployeeRequiredMixin` (`jobsapp/mixins.py:9-10`), which
      raises `PermissionDenied` for any non-employee. Resumes are a candidate-only feature, so hide the
      button from every non-employee account (employer, blank role) — do not loosen the server-side gate,
      which is correct. Audit the rest of the same page for the same pattern while there: the template
      cards and the create-resume modal (`templates.html:47-115`) post to `employee-resume-create`
      (`resume_cv/views.py:48`, same mixin), so employers and guests are offered an action that can only
      fail for them — hide it or replace it with a short "sign in as a candidate" explanation, keeping
      template browsing itself public as already decided. Regression tests: employer templates page has
      no My resumes link (direct hit still 403), employee still sees the button and gets 200, guest
      unchanged.
- [x] **Fix the glued-together count lines ("Showing1 company") everywhere they occur:** on the companies
      page the line under the search bar renders `Showing<strong>1</strong> company` — the number runs
      straight into "Showing" with no space (`templates/jobs/company/list.html:35-36`; verified in the
      raw HTML 2026-12-11, and the Bangla page shows the whole line in English: "Showing" has an empty
      `.po` entry and "compan…"/"on this page" are untranslated fragments). The same pattern sits on the
      jobs and search pages (`templates/jobs/jobs.html:112`, `templates/jobs/search.html:112`,
      `{% trans "We found" %}<strong>…`). Do not just add a space: rewrite each count line as one
      `{% blocktrans %}` sentence with a count and `{% plural %}` (the emails already do this, e.g.
      `templates/emails/deadline_reminder.html:27`) so the spacing and the plural are correct in English
      and Bangla, with proper Bangla `.po` entries and the `.mo` recompiled. Then audit every other place
      a `{% trans %}` sits directly against an element or variable with no whitespace and fix the ones
      that render glued together — known candidates: `{% trans "Applied for" %}<strong>…` in
      `employer/all-applicants.html:81` and `applied-applicant-view.html:21`, "People who applied for"
      in `employer/applicants.html:21`, and the split heading in `home.html:356`. Check the rendered
      text (not just the template) in both languages, and add tests asserting a space around the number
      on the three count lines.
- [x] **Upgrade the all-applicants page: photo/person avatar, smart bulk select, clearer action buttons,
      and a grid/list switcher** (`/en/employer/dashboard/all-applicants/`,
      `templates/jobs/employer/all-applicants.html`, `static/css/employer.css:340-363`,
      `ApplicantsListView` in `jobsapp/views/employer.py:226-266`):
      - **Avatar on every card:** show the applicant's photo when they have one, otherwise a person icon
        centred in the same 56px circle. Today the fallback is initials in a `<span>` sharing the
        `<img>` class (`all-applicants.html:71`), which has no centring, so it renders as loose text.
      - **Smart select UI:** replace the bare checkbox + "Select" label (`all-applicants.html:72`) with a
        proper selection control — a custom-styled checkbox with a 44px hit area, the card visibly
        highlighted when selected, a select-all control for the page, and a selected-count readout.
      - **Download/Accept/Reject buttons:** group them into one toolbar with the filters instead of the
        lone small Download CSV button under the filter form (`all-applicants.html:61`) and the
        always-enabled Accept/Reject buttons above the grid (`all-applicants.html:66-67`). Give Accept a
        primary treatment, Reject a clear destructive outline, Download an icon, and disable the bulk
        buttons until at least one applicant is selected (server-side behaviour unchanged).
      - **Grid/list switcher:** add a list view (one applicant per row: avatar, name, status, job, date,
        actions) beside today's grid, with a segmented grid/list toggle (`aria-pressed`, inline SVG
        icons). Drive it from a `?view=grid|list` parameter validated in the view so it survives the
        filters and pagination (the pagination links today keep only `status` — carry `q`, `job`,
        `sort` and `view` through as well), defaults to grid, and needs no JavaScript to work.
      Screenshot-check grid and list at desktop and mobile widths, in English and Bangla, with zero, one
      and several cards selected.
- [x] **Define one custom select UI and use it everywhere, language toggles included, with thin
      scrollbars:** today every page stylesheet restyles fields its own way on top of the shared base
      (`static/css/custom.css:1209-1238`, chevron at `:1368-1378`; overrides in `jobs-browse.css:80`,
      `employer.css:327,549`, `employee.css:87,303`, `company.css:99`, `job-form.css:146`,
      `auth.css:82`), and at least one select has no class at all and renders as a raw browser default
      (`templates/jobs/employer/candidates.html:19`). Define a single select component in `custom.css`
      from the `--sd-*` tokens — keep the native `<select>` element (keyboard- and screen-reader-friendly,
      native picker on phones, works without JavaScript) and style it: 44px minimum height, one chevron
      (never an arrow), hover border, a visible `focus-visible` outline, and clear disabled/invalid
      states, with a no-chevron variant for `multiple`. Apply it to every select on every page (40 in 11
      templates: job/search filters, job create/update, company size, onboarding, my-applications,
      all-applicants, applicant status, candidate invite — plus any Django-widget selects rendered via
      `{{ form… }}`), give the classless one its class, theme the select2 tags widgets
      (`create.html:102`, `update.html:111`) to match, and strip the per-page overrides down to
      width/layout only. Restyle the language toggles in the same visual language — same border, radius,
      chevron rotation, hover/active sage-and-primary states and focus outline, adapted to the navbar's
      40px row height: the desktop dropdown (`templates/lang_selector.html:5-43`,
      `custom.css:319-351`) and the mobile pill segments (`custom.css:788-820`), behaviour (POST
      `set_language`, scroll-position restore) unchanged. Wherever something scrolls — dropdown menus,
      the mobile panel, multi-select listboxes, select2 results, table wraps — use the thin customised
      bar already defined globally (`custom.css:46-74`) and check no page stylesheet brings back a thick
      default; a native select's pop-up list is drawn by the browser/OS and cannot be themed beyond
      this, which is another reason to keep the native element. Update the select and language rows in
      `docs/DESIGN.md` in the same commit, and screenshot-check every select and both lang toggles at
      desktop and mobile widths, in English and Bangla, including open, focused, disabled and invalid
      states.
- [x] **Give every input box the same height site-wide:** single-line controls drift today — 44px in the
      shared base (`static/css/custom.css:1209-1211`) and the jobs/job-form pages, but 2.5rem (40px) in the
      employer/employee filter fields (`employer.css:330`, `employee.css:90`), 2.6rem in employer/employee/
      company/auth fields (`employer.css:552`, `employee.css:306`, `company.css:102`, `auth.css:85`), and
      no minimum height at all in the resume modal (`resumes.css:261-265`), so inputs, selects and the
      buttons beside them line up at a different height on every page. Introduce one control-height token
      in `custom.css` (44px, matching the existing touch-target standard) and apply it as a fixed
      border-box `height` — with one font-size/line-height — to every single-line control: text, search,
      email, password, tel, url and number inputs, single selects, and Django-widget equivalents, then
      delete or align the per-page `min-height` overrides above so page stylesheets keep only their
      colours, borders and layout. Textareas keep multi-line heights but from a small standard set
      (120px general, 200px for long job/company text), multi-selects and select2 keep a 44px minimum and
      grow with their chips, and in filter bars/search heroes the input, select and submit button must
      all render at the same height on one baseline. Explicit exceptions, not oversights: checkboxes and
      radios, file inputs, and the resume builder's own editor controls (vendored GrapesJS) stay as they
      are. Do it with or straight after the custom-select task above, since both touch the same rules;
      update the forms row in `docs/DESIGN.md`, and verify the rendered heights match — measured, not
      eyeballed — on representative pages (home hero, jobs/search/company filters, auth, contact,
      job form, company form, employer/employee profiles and filters, resume modal) at desktop and
      mobile widths in English and Bangla.
- [x] **Remove every remote asset from the email templates so each mail is fully self-contained:** the
      app will be presented from localhost, and an email client on any other machine cannot load an
      asset hosted at `http://127.0.0.1:8000/…` (or any other server), so anything fetched breaks in
      the mailbox. Audit found one fetched reference: the hosted-logo branch
      `<img src="{{ logo_url }}">` at `templates/emails/base.html:41` — currently dead code (no sender
      in `jobsapp/notifications.py` or `accounts/notifications.py` passes `logo_url`), but it is exactly
      where an absolute localhost logo URL would come from. Delete that branch and every `logo_url`
      mention (`docs/DESIGN.md:109,123`) so the embedded header is the only path. The logo mark and the
      per-template icons are inline SVG today (`templates/emails/_logo_mark.html`, the `icon` blocks):
      they need no fetch, but several mail clients strip SVG, so pick the embedded treatment that holds
      up in practice for the presentation (inline SVG kept only if the presentation mail client renders
      it, otherwise CSS/text tiles or a PNG embedded in the message) — the requirement either way is
      zero fetched assets. Cover all eight email types and every sender (notifications, verify,
      password changed, password reset), keep the font stacks as-is (named fonts with system fallbacks,
      no webfonts or `@import`, per `docs/DESIGN.md:113,128`), and leave ordinary action links alone —
      they are links, not assets. Add a regression test that renders every email template in English
      and Bangla and asserts no `src="http`, `url(http`, `@import` or `<link` appears while the logo
      and wordmark still do, update `docs/DESIGN.md` section 9 in the same commit, and verify by sending
      each mail type to a local mailbox and opening it with images/network blocked.

## P1: documents (do last; they quote the final app)

Report (`../report`), proposal (`../proposal`), deck (`../presentation`), all in .docx/.pptx plus PDF, rebuilt with
`../tools/`:

- [x] `docs/TEST-PLAN.md:10` still says 136 and keeps the 50-test baseline and T24: rewrite it for the current 172
      tests — then recount once the P0/P1 regression tests above land.
- [x] **Frame as deployment-ready:** (app deployed path built and documented; report/proposal/deck rebuild deferred — see TOTEST.md) deployment chapter/slides describe the production setup actually built above
      (settings hardening, static/media, health check, error pages, Docker/gunicorn path, backups, env config), plus a
      live-demo script and a checklist slide. Do not claim anything not built and run. Note the four 2026-12-11 review
      reports (`docs/*REVIEW*`, `docs/*TEST-REPORT*`) in the report's testing chapter if the owner wants them cited.
- [x] Rebuild `../sondhan.zip` as the very last step (`git archive --format=zip --prefix=sondhan/ -o ../sondhan.zip HEAD`).

## P2: features next, in the order the reviews rank them

- [x] **Applicant handling at volume:** search applicants by name or skill, filter by status and job together, sort by
      date or match, select several at once (accept/reject), and download the applicant list as CSV (owner-scoped
      streaming response). Today: an unpaginated all-applicants list with a status-only filter.
- [x] **Candidate search (talent pool):** browse seekers by matching skills who have not applied, save promising
      profiles, invite them to apply. This is the missing half of "skill-first hiring" — today skills only rank people
      who already applied. Needs a visibility/opt-in decision for seeker profiles first.
- [x] **In-platform contact:** message a candidate from the applicant page (or at least record that contact happened)
      instead of a bare `mailto:` that throws the employer out of the platform with no record.
- [x] **Ways back in (retention), both sides:** saved-search job alerts by email as a daily digest (a management command
      the owner schedules — no scheduler dependency in the app), deadline reminders for saved jobs, deadline-approaching
      reminders to employers, and an in-app notification list (created on apply/status-change; cheap once the pipeline
      item records transitions). Also: similar jobs on the detail page, more from this company with full card facts,
      share (copy link, message/email intent) and print/save-job-as-PDF — sharing is how jobs travel in Bangladesh and
      there is no share control today — recently viewed jobs, and follow-a-company (email on new post, on the
      same saved-search plumbing). Favourites hygiene: filled/expired saves badged or cleared on Favorites and My
      applications, "Closes in N days" urgency on cards and detail, and Apply on the favourite row (the visibility
      fix itself is P0 above).
- [x] **Trust and help:** report-a-job (scam/wrong details) one-line form plus an admin queue stub; a short FAQ /
      hiring-tips page and a working contact route beyond the footer `mailto:` (the entire support system today).
- [x] **Posting insight:** job views and apply conversion, applications over time, on the analytics page (today only
      per-job status counts). Needs a view counter on the detail view; keep it simple and bot-naive for a demo.
      `is_featured` gets an explained admin/employer-facing control or is removed from the employer surface (the P0
      bundle already stops self-service setting via form/API tampering).
- [x] **Matching realism:** (synonyms done 2026-12-11; must-have/skills + years matching remain — see TOTEST.md) normalise skill tokens beyond lowercase (synonyms: JS = JavaScript, React.js = react —
      one shared normaliser in `jobsapp/matching.py` applied to both sides, tag-chip input in P1 prevents most
      misses), must-have vs nice-to-have skills on a job, and years-of-experience matching. Today the score is an
      exact string overlap, honest but brittle.
- [x] **Screening questions per job:** employer-defined questions answered at apply time, shown with the application.
      Small once the apply flow (P1) exists; skip if the demo schedule is tight.
- [x] **Account basics:** change email (with verification), delete account (with its cascade explained), on top of the
      email-verification flow in the P1 email item. Registration confirmation of "email already exists" is an accepted
      enumeration risk (note only; the login and reset surfaces are already generic).
- [x] **Resume management and the phone editor:** delete, duplicate, rename and default choice on My resumes (none exist
      today); template category chips on the templates page are inert `<span>`s that filter nothing — make them filter;
      every template is labelled Free/Premium with no difference — explain it or drop the badge; and the full
      phone-usable builder editing path beyond the P1 preview/download fallback.
- [ ] **Team accounts:** (deferred deliberately past the demo, per item text) invite a colleague/recruiter to manage the same company and jobs. Large: `Company.user` is a
      single FK and every ownership filter in the app assumes one owner, so this needs a membership model and a sweep of
      all querysets. Defer deliberately past the demo; do not half-build it.
- [x] **Low consistency/security hygiene** (backend L-08/L-10 leftovers): resume `load-template` accepts any logged-in
      role while create is employee-only, and `UserResumeListView` lacks the employee mixin its siblings have; the custom
      DRF error handler puts `str(exc)` into `message` for non-validation errors (messy, low leak); password-reset links
      are built from the request Host (keep `ALLOWED_HOSTS` loopback/real-domain, and `SECURE_PROXY_SSL_HEADER` behind a
      proxy so links do not downgrade to http); delete the dead `is_active` branch in the login form (unreachable —
      `authenticate()` returns `None` for inactive users first; the generic message already satisfies the old TODO).
      Two deliberate choices to confirm and document rather than "fix": the resume templates list stays public to guests
      (a marketing page, asserted by a repo test; create stays login-gated), and categories/tags stay admin- or
      `setup_demo`-managed with no public create UI (the frontend review had to seed a tag via ORM — that is acceptable
      if documented as intended).
- [x] Delete unused upstream leftovers: `media/` (392K tracked PNGs; `MEDIA_ROOT` is `mediafiles/`), `screenshots/` (3M,
      upstream PNGs, unused), `provisioning/` (grafana, prometheus), `deployment/nginx` unless the Docker path keeps it,
      `.github/ISSUE_TEMPLATE`, pre-commit config if unused, `utils/filename.py`/`namedtuples.py` if unused, Makefile
      `bi` and `delete` targets, `__pycache__`, unused imports, empty test stubs (`resume_cv/tests.py`).
- [x] Reduce API surface for a demo: decide on `rest_framework.authtoken`, `token_blacklist`, public `/api/swagger`
      (gating/removing the Swaggers is P1 above; this is the keep-or-drop decision for the rest).
- [x] Update `PRODUCT.md` Users section (candidates are missing) and drop its "prefers-reduced-motion" line (we do not gate motion).

## Verification still needed

- [ ] Run on a real Windows 10 PC (`setup.bat`, `run.bat`); real SMTP test (done 2026-12-11 via Gmail SMTP);
      check the name "Sondhan" is not taken;
      confirm the licence of the hero illustration source (`~/Downloads/20822846_NA_October_10.svg`) and credit it in
      the docs if required; decide whether to push to GitHub; stop the local dev server on :8000 when done. Tap the
      mobile header menu on a real phone (the reviews used emulated 390px/360px viewports; the scripted tap did not
      toggle the menu while `element.click()` did, so confirm the real tap), screenshot the logged-in *seeker* pages on
      mobile (the review browser session was an employer account; seeker flows were covered by test client only), and
      do a screen-reader/keyboard pass over register → apply → dashboard and a light load sanity check (dashboard/
      search under seeded volume) — neither was covered by any of the four reviews.

## Done
- Documents rebuilt (2026-12-11): report (212 tests, deployment chapter, Appendix C live-demo script,
  reviews cited, 82pp docx+pdf), deck (212, Django 6.1, limits corrected, new deployment-checklist slide 17),
  proposal .md stack updated (submitted docx/PDF left as-is)
- TOTEST pass (2026-12-11): full suite 209 OK, deploy check clean, makemessages round-trip,
  digest seeded, query counts 5-8 under volume, label/alt audit clean, Docker build+run verified,
  real SMTP sends for all 6 mail types, emulated mobile screenshots/tap/Bangla visual checks.
  Remaining manual items (real Windows/phone, name+licence, GitHub decision) stay in TOTEST.md.
- Owner-review fixes (added to TODO 2026-12-11, done same day): contact form (styled button, subject field,
  validated Django form + honeypot + per-IP throttle), FAQ restyle with details/summary + still-have-questions
  section, About page leaked-tag fix + fuller copy with live counts, footer logo inline-flex cascade fix,
  resume-templates gating for employers/guests, glued count lines rewritten as blocktrans plurals
- Implemented the 2026-12-11 TODO in order (same day): P0 security bundle, live-job scope, resume-create fix,
  job-edit field/tag fixes, guarded inputs, profile-photo enctype, single duplicate-apply message
- P1 deployment path (one Dockerfile/gunicorn/entrypoint), security settings + CSP report-only, branded errors,
  health/robots/sitemap, social-auth removal, API hardening (throttling, pagination, minimisation, validation),
  bilingual sweep (templates + Python gettext, 800+ msgids), real apply flow + pipeline stages + all emails wired
- P1 search/matching/profiles and employer operations (lifecycle controls, candidate search, saved-search alerts
  command, in-app notifications, screening questions, account email-change/delete), UI/mobile polish
- Regression suite `tests/test_todo_regressions.py` (35 tests); full suite 202 tests OK; heavy/manual checks in TOTEST.md
- Rebrand to Sondhan, palette, logo, fonts (Inter, Noto Sans Bengali)
- Hero illustration with the seated person from the reference file, search divider, stat cards, CTA band
- Social login buttons removed from the UI; "Final year project." removed from the app
- Site-wide typography and UI design system
- Docs: AGENTS.md, TODO.md, ARCHITECTURE.md, DESIGN.md
- Navbar and footer redesigned: slim sticky translucent bar (sage active state, one filled Register button, avatar
  account card with identity header), mobile panel with open lists and language chips, dark footer with fixed
  `--sf-*` variables and a stray-brace repair; footer "Post a job" hidden for job seekers; broken FA5 icon names
  in the account menus replaced with the FA4.7 equivalents they never had
- Language switch keeps the same page, query string and scroll position
- Resume builder seeded with 3 templates, login/ownership checks, CSRF-safe save/load, PDF export works (pure Python)
- Favorite, logout and mark-filled now POST+CSRF; no state changes on GET
- Static files: WhiteNoise CompressedStaticFilesStorage, collectstatic tested with DEBUG=False
- Media files served in production via URL pattern; no DEBUG dependence
- Offline deps: toastr, select2 vendored; TinyMCE removed; IE shims deleted
- Avatar profile dropdown (initials fallback), employee tabs read the URL name, wider edit-profile
- Project moved to `~/projects/fyp/sondhan` as one squashed commit; zip bundle and docs renamed
- History squashed into a single initial commit; older hashes above were dropped
- Report, proposal and deck rebuilt for the 163-test build, real names and no upstream credit; PDFs removed except the submitted proposal
- Screenshots restored to `../assets/screenshots/` after the folder cleanup, and the report .docx rebuilt from Markdown (80 pages)
- Upgraded Django 5.1.2 to 6.1.4 and every other dependency to its latest release (2026-12-11); Python 3.12+ now required,
  mail settings moved to `MAILERS`, social-auth exceptions ported to core 7.x names; 172 tests pass, demo DB migrated
- University, department, student name/batch, supervisor, HoD, dates, acknowledgement names; access dates on the seven
  web references; no "[citation to be confirmed]" notes left
- Web login uses one generic "Wrong email or password." message (verified again in the 2026-12-11 reviews; the old
  "login reveals which emails exist" item was already satisfied and is closed — the unreachable `is_active` branch is
  tracked under P2 hygiene)
- Four 2026-12-11 reviews consolidated here (backend, frontend, employer, seeker): deduplicated, gaps added,
  priority-sorted (P0 → P1 deployment/bilingual/core loop → documents → P2). No code fixes from them yet
