# TODO

The one list of work left. Read `AGENTS.md` first. Rules: add every new item here (nothing lives only in chat); when an
item is finished, delete it from "Next" and add one line to "Done" with the commit hash (keep Done to about 15 lines,
git has the rest); if it changes structure, tokens or behaviour, update `docs/ARCHITECTURE.md` / `docs/DESIGN.md` in the
same commit.

**Goal of the hand-over:** the app is completely functional and *presented as deployment-ready* (it stays a demo that
runs on Windows 10). Order of work: P0 blockers, then P1, then the documents (they quote the final app), then P2.

## P0: blockers for "completely functional"
- [x] **Resume builder is empty:** no `ResumeCvTemplate` / `ResumeCvCategory` exist after `setup_demo`, so `/en/templates`
      is a dead end. Seed 2 or 3 templates (in `setup_demo` or a data migration) and verify create, edit, save, list.
- [x] **Resume security (resume_cv/views.py, jobs/urls.py:44-45):** `resume_builder`, `update_builder`, `load_builder`,
      `download_resume` have no login or ownership check; `update_builder` is `csrf_exempt`; a missing id gives a 500.
      Add `login_required`, filter by `request.user`, `get_object_or_404`, remove `csrf_exempt` (send the token from JS).
- [x] **PDF export:** WeasyPrint is not installed, so `/en/download-as-pdf/<id>/` returns 503. Either add a pure-Python
      PDF path that works on Windows, or remove the button; never show a broken button.
- [x] **State changes on GET:** `favorite/?job_id=` gives a 500 (jobsapp/views/home.py:168), logout is GET and redirects to
      unprefixed `/login` (accounts/views.py:107), `mark-filled/<id>/` changes data on GET (employer/dashboard.html:138).
      Make them POST + CSRF, validate input, redirect to a prefixed URL.
- [x] **Static files with `DEBUG=False`:** every `/static/` file 404s without `collectstatic`. Set
      `STORAGES`/`CompressedManifestStaticFilesStorage`, document and script `collectstatic`, test once with `DEBUG=False`.
- [x] **Media with `DEBUG=False`:** `/media/` is served only in DEBUG (jobs/urls.py end). Serve uploads in production
      (WhiteNoise root or documented nginx mapping) so logos, avatars and resumes show.
- [x] **Offline dependencies:** toastr (every page, base.html:33 and :257), select2 and TinyMCE (jobs/create.html,
      update.html) load from cdnjs; `oss.maxcdn` html5shiv/respond are also external. Vendor them in `static/vendor/`
      (or replace) and delete the IE shims, so the app works with no internet.

## P1: bilingual (English + Bangla) must be real
- [ ] **26 templates are English-only.** Add `{% trans %}`/`{% blocktrans %}` and Bangla `.po` entries, then compile:
      `about_us.html`; `accounts/employee|employer/register.html`; `jobs/jobs.html`, `details.html`, `search.html`,
      `create.html`, `update.html`; `jobs/company/` (list, detail, featured, create, update); `jobs/employee/`
      (edit-profile, favorites, my-applications); `jobs/employer/` (dashboard, analytics, all-applicants, applicants,
      applied-applicant-view, edit-profile); `resumes/` (builder, templates, user_resumes). Also `home.html:636-638`
      hard-coded "Part time" / "Internship" badges and the "Start Your Journey With Us" block.
- [ ] **Python strings use no gettext at all:** model choices (jobsapp/models.py:13-50: Full time, Remote, Entry level,
      Per month...), form labels and errors (accounts/forms.py:19-160, jobsapp/forms.py:14-144), flash messages
      (jobsapp/views/company.py:75,98; home.py:127,145; employer.py:170,261-267; accounts/views.py:111), empty labels
      "Select a company/category", status option text in all-applicants.html:29, the meta description. Wrap with
      `gettext_lazy`, run `makemessages -l bn`, translate, `compilemessages`.
- [ ] Bangla check on every page (line-height, no clipped text, fonts) and extend `tests/test_bangla.py` to render each
      `/bn/...` page and assert one Bangla string.

## P1: presented as deployment-ready
- [ ] **Security settings block (env driven, on when `DEBUG=False`):** `SECURE_SSL_REDIRECT`, HSTS, secure session and
      CSRF cookies, `SECURE_PROXY_SSL_HEADER`; target a clean `manage.py check --deploy`.
- [ ] **Branded `404.html` and `500.html`** (+ handler tests), `/robots.txt` (with `Sitemap:`), root `/favicon.ico`,
      `/healthz` (200, no login).
- [ ] **Sitemap:** Site domain is `example.com`; set it in `setup_demo`, list only real public pages (not `/favorite/`),
      serve at `/sitemap.xml`.
- [ ] **Meta/SEO:** per-page `<title>`, description (translated), `og:title/description/url/type`, absolute `og:image`.
- [ ] **One working deploy path.** Dockerfile and Dockerfile.prod run `cp .env.dev.sample .env` (file missing) so builds
      fail; Dockerfile.prod installs pango/cairo for WeasyPrint; docker-compose.yml starts prometheus/grafana/node-exporter
      the app does not use; entrypoint.prod.sh is commented out; Procfile and prod compose use gunicorn which is not in
      requirements.txt; `runtime.txt` is now python-3.12.3 and the CI workflow uses Python 3.12 (Django 6.1.4, upgraded
      2026-12-11). Decide one path (suggest: Dockerfile +
      gunicorn + WhiteNoise + entrypoint with `migrate` and `collectstatic`; keep waitress/`run.bat` for Windows),
      fix or delete the rest, check `.github/workflows/pythonapp.yml` against the lean
      requirements (its `black` step is not in requirements.txt), then actually build and run it once.
- [ ] `docs/DEPLOY-FREE.md` says it was never tested: dry-run it and fix; document the media mapping
      (the EMAIL_* variables are now in `.env.sample`).
- [ ] **Remove the social-auth leftovers** (backends in settings.py, pipeline, `social-auth/` URL, `social-auth-*` in
      requirements) so "no social login" is true; delete LinkedIn/Facebook URL fields (models.py:69-70, serializers) or keep deliberately.
- [ ] Login errors reveal which emails exist ("User Does Not Exist." / "Password Does not Match.",
      accounts/forms.py:120-122): use one generic message.
- [ ] Decide on the demo seed: rebuild `db.sqlite3` with `setup_demo` before hand-over; it holds demo users with a public
      password (README.md:30); keep `.env` untracked.

## P1: UI polish (see `docs/DESIGN.md`)
- [ ] **Register pages:** the Candidate / Employer switch is at the bottom; move it to the top as a two-option toggle
      (current role highlighted, links to the other page), translated for Bangla.
- [ ] One status pill class: green published, saffron pending, grey closed (dashboard "Published" is grey; home.html
      uses Bootstrap `badge-*`).
- [ ] Sentence-case titles and form labels ("First Name", "Confirm Password", "Company Name", "Applicants").
- [ ] Visible labels on the filter inputs (`jobs.html:24-40`, `search.html`) and `label for` pairs on employer forms.
- [ ] Screenshot-check pages not yet viewed after the design pass: analytics, resume pages, my applications, company
      create/edit, employer profile; Bangla for all pages except home.
- [ ] **Wire the remaining email templates** (`templates/emails/`; password reset and password-changed
      confirmation are wired since 2026-12-11): add `.txt` counterparts for verify, application
      submitted/new, status, job filled and deadline reminder, switch `jobsapp/notifications.py` to
      multipart `EmailMultiAlternatives` rendering, send the same status email from the REST status
      endpoint (`jobsapp/api/views/employer.py:94-118`), add application-submitted + new-application
      notifications, build the email-verification flow, then delete the `email-preview/` renders.
- [ ] Move the inline `<style>` blocks (home.html ~770 lines, jobs/employer/applicants.html, resumes/builder.html) and
      the 9 `style=""` attributes into `custom.css` or page CSS.

## P1: documents (do last; they quote the final app)
Report (`../report`), proposal (`../proposal`), deck (`../presentation`), all in .docx/.pptx plus PDF, rebuilt with
`../tools/`:
- [x] Report, proposal and deck rewritten for the 163-test build and the Sondhan identity: real names (no ID lines, at
      the owner's request), no upstream project, MIT credit or commit hashes anywhere, Chapter 1.5 "What the System
      Does" with a feature-to-evidence table, new Table 6.1 (163 tests by area), Appendix B as a work summary, deck
      placeholders filled and the stale chart changed to 163 tests + 10 manual checks. All PDFs deleted except the
      submitted proposal PDF; the two .docx are rebuilt from Markdown and no PDF is built.
- [ ] `docs/TEST-PLAN.md:10` still says 136 and keeps the 50-test baseline and T24: rewrite it for 163 tests.
- [ ] **Frame as deployment-ready:** deployment chapter/slides describe the production setup actually built above
      (settings hardening, static/media, health check, error pages, Docker/gunicorn path, backups, env config), plus a
      live-demo script and a checklist slide. Do not claim anything not built and run.
- [ ] Rebuild `../sondhan.zip` as the very last step (`git archive --format=zip --prefix=sondhan/ -o ../sondhan.zip HEAD`).

## P2: cleanup
- [ ] Delete unused upstream leftovers: `media/` (392K tracked PNGs; `MEDIA_ROOT` is `mediafiles/`), `screenshots/` (3M,
      upstream PNGs, unused), `provisioning/` (grafana, prometheus), `deployment/nginx` unless the Docker path keeps it,
      `.github/ISSUE_TEMPLATE`, pre-commit config if unused, `utils/filename.py`/`namedtuples.py` if unused, Makefile
      `bi` and `delete` targets, `__pycache__`, unused imports, empty test stubs (`resume_cv/tests.py`).
- [ ] Reduce API surface for a demo: decide on `rest_framework.authtoken`, `token_blacklist`, public `/api/swagger`.
- [ ] Update `PRODUCT.md` Users section (candidates are missing) and drop its "prefers-reduced-motion" line (we do not gate motion).

## Student-owned placeholders (cannot be filled by an agent)
- [x] University, department, student name/batch, supervisor, HoD, dates, acknowledgement names
- [x] Access dates on the seven web references; no "[citation to be confirmed]" notes left

## Verification still needed
- [ ] Run on a real Windows 10 PC (`setup.bat`, `run.bat`); real SMTP test (done 2026-12-11 via Gmail SMTP);
      check the name "Sondhan" is not taken;
      confirm the licence of the hero illustration source (`~/Downloads/20822846_NA_October_10.svg`) and credit it in
      the docs if required; decide whether to push to GitHub; stop the local dev server on :8000 when done.

## Done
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
