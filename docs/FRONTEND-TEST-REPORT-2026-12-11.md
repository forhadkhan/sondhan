# Frontend test report — 2026-12-11 (read-only)

Complete end-user + code test run. No app code or data was changed by this test:
all POST flows ran against an isolated in-memory Django test database, and the
live `:8000` server was only ever sent GET requests. `git status` after the run
showed `db.sqlite3` (tracked) unchanged; one disclosed, immediately-reverted
media-file side effect is noted under Notes. (Two unrelated changes appeared in the working
tree during the run from a parallel session — the "Employer review follow-ups"
section in `TODO.md` and the new `docs/EMPLOYER-REVIEW.md`; see Notes.)

Reproduce:

```bash
./venv/bin/python manage.py test            # code tests
./venv/bin/python /tmp/opencode/sondhan_e2e.py test        # end-user journeys (121 checks)
./venv/bin/python /tmp/opencode/sondhan_e2e_addendum.py test
```

## Verdict

The app is broadly functional end to end. **One blocking UI bug**: creating a
resume from the templates page crashes with a 500 (details below). Everything
else a visitor, candidate or employer does through the UI works. The 172-test
code suite passes, but it does not cover that resume-create POST, which is why
the bug is still there.

## Code tests

- `./venv/bin/python manage.py test` — **172/172 pass** (1.5 s).
- `manage.py check` — 0 issues.
- `manage.py check --deploy` — 5 warnings, all already tracked in TODO P1
  ("Security settings block"): HSTS unset, `SECURE_SSL_REDIRECT` off,
  `SESSION_COOKIE_SECURE` / `CSRF_COOKIE_SECURE` off, and `DEBUG=True`
  (local `.env`).

## End-user test: 119/121 checks pass

Scripted browser-equivalent journeys (Django test client against a seeded
test DB): guest browsing, candidate register → apply → favorite → profile →
resume builder → password change → re-login, employer register → company →
post job → edit → read applications → respond → mark filled, role separation,
admin login, Bangla (`/bn/`) sweep, plus rendered-HTML audits.

### Failures (2, both real)

1. **Resume creation via the UI returns 500.**
   `POST /en/employee/resume-cv/create` (the form on the templates page)
   raises `NoReverseMatch: 'resume_cv' is not a registered namespace` at
   `resume_cv/views.py:53`. Both branches are broken: line 53 reverses
   `resume_cv:builder` on success and line 55 reverses `resume_cv:templates`
   on validation failure — the resume URLs are registered under the `jobs:`
   namespace (`jobsapp/urls.py`), so neither name exists. On the valid branch
   the resume row is saved *before* the crash, so the user gets an error page
   but the resume silently exists in "My resumes". The builder itself, saving
   from it, and PDF download all work fine once a resume exists. No existing
   test POSTs to `ResumeCVCreateView` (the resume tests create rows via the
   ORM), which is why the 172-test suite is green. Fix: reverse
   `jobs:employee-resume-builder` / `jobs:employee-resume-templates`, and add
   a POST test for the create view.
2. **404 page is the unbranded Django default** (no `404.html` template).
   Already tracked in TODO P1 ("Branded `404.html` and `500.html`"); confirmed
   still open. Status code itself is correct (404, not 500).

### Corroborated from the parallel employer review

Four claims in `docs/EMPLOYER-REVIEW.md` were re-verified independently with
browser-accurate requests (the main run's employer-edit check passed only
because the script sent fields the real form does not render):

- **Draft and expired jobs are public**: a `draft` job appears on the guest
  `/en/jobs/` list and its detail page returns 200; so does a job past its
  application deadline.
- **Job edit wipes hidden fields**: editing a job the way a browser does
  (the create/update templates have no inputs for `responsibilities`,
  `requirements`, `salary_min/max`) blanks `responsibilities` and
  `requirements` on every save.
- **`GET /en/employer/dashboard/all-applicants/?status=abc` is a 500.**
- **Profile forms lack `enctype="multipart/form-data"`**: both the employer
  (`/en/employer/profile/update/`) and candidate (`/en/employee/profile/`)
  forms render as `<form action="" method="post">`, so the avatar/logo file
  input never actually uploads.

### What passed (highlights)

- Guest: home (EN + BN), jobs list, search, job/company detail, companies,
  featured, about — all 200; unknown job/page correctly 404.
- Candidate: register via UI (incl. mismatched-password rejection),
  auto-login, apply (duplicate-safe, POST-only), favorite toggle, profile
  update with skills, password change + login with the new password,
  POST-only logout (GET is 405).
- Employer: register via UI, create company, post job (visible to guests
  immediately), edit job, dashboard/all-applicants/per-applicant/analytics
  pages, send "Accepted" response the candidate then sees, mark-filled
  (POST-only; GET is 405).
- Security boundaries: guests are redirected to login from every private
  page; candidates get 403 on employer pages and vice versa; another user
  gets 404 (not the data) for someone else's resume builder and PDF;
  wrong-password login shows one generic "Wrong email or password." message.
- Admin: login and index work, branded "Sondhan administration".

### Frontend audits (rendered HTML)

- **No external assets**: zero `http(s)://` script/stylesheet references on
  guest pages — the offline requirement holds.
- **Static files**: all 31 `/static/` assets referenced by guest pages exist
  on disk; on the live `:8000` server all 24 assets referenced by the home
  page return 200, and all 12 public EN/BN pages return 200.
- **No dead internal links** among the 34 unique links on guest pages.
- No emoji in the UI; `lang="en"`/`lang="bn"` correct; `<title>` present;
  the removed marketing claims ("Millions of jobs", app-store badges, …)
  and any "Final year project" text are absent; all form inputs are named.
- Bangla: every `/bn/` guest page renders 200 and the home hero is properly
  translated, but spot-checks confirm the known TODO P1 gap — e.g. the
  `/bn/jobs/` heading still reads "Find a job you will love" in English and
  the meta description is English on Bangla pages.

### Notes

- Guests can open `/en/employee/templates` (200). This appears intentional —
  a repo test asserts the public listing — and the create POST is
  login-gated, so it is recorded as a note, not a failure.
- Category/tag seeding for the employer journey used `setup_demo` data plus
  one ORM-created tag; there is no public category-create UI to test.
- Working-tree caveat: during this run a parallel session added the
  "Employer review follow-ups" section to `TODO.md` (+29 lines) and created
  `docs/EMPLOYER-REVIEW.md`. This test did not touch either; the only repo
  writes from this run are this report and one new TODO line for the resume
  bug.
- Disclosure: one ad-hoc verification snippet was run via stdin without the
  `test` argv flag, so the settings `TESTING` media redirect did not apply
  and `setup_demo` wrote 3 seeded thumbnail PNGs into the real
  `mediafiles/resumes/2026/12/11/`. All database writes still went to the
  in-memory test DB (`db.sqlite3` is tracked and unchanged). The 3 PNGs were
  deleted immediately after the self-review caught them; `git status` is
  clean of them. Test scripts live outside the repo in
  `/tmp/opencode/sondhan_e2e.py` and `sondhan_e2e_addendum.py` (run them with
  the literal `test` argument).
