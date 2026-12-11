# To test properly (deferred heavy checks)

Quick related tests run during implementation; the items below need a fuller or
manual pass. Work through this list after implementation, then move findings
back into `TODO.md` as fix items.

## Manual / real-environment checks

- [ ] Real Windows 10 PC: `setup.bat` + `run.bat`, then register -> post job -> apply -> respond loop.
- [ ] Real phone: tap the mobile header menu (scripted tap did not toggle in reviews; `element.click()` did).
- [ ] Mobile screenshots of logged-in seeker pages (reviews used an employer account; seeker was test-client only).
- [ ] Screen-reader / keyboard pass: register -> apply -> dashboard.
- [ ] Bangla visual check on every page (line-height, clipping, fonts), not just string presence.
- [ ] Screenshot-check desktop + mobile: analytics, resume pages, my applications, company create/edit,
      employer profile, candidate search, job alerts pages.
- [ ] Light load sanity: dashboard/search/all-applicants under seeded volume (query counts).
- [ ] Real SMTP send for every wired mail type (verify, submitted, new application, status, filled, deadline).
- [ ] Docker build and run once (`Dockerfile` + gunicorn path), `collectstatic` with `DEBUG=False`.
- [ ] `docs/DEPLOY-FREE.md` dry run end to end.
- [ ] Check the name "Sondhan" is not taken; confirm hero illustration licence (`~/Downloads/20822846_NA_October_10.svg`).
- [ ] Decide whether to push to GitHub; stop the dev server on :8000 when done (owner's server).

## Automated suites to run in full at the end

- [ ] Full `./venv/bin/python manage.py test` once on final code.
- [ ] `manage.py check --deploy` with `DEBUG=False` and a real `SECRET_KEY`/`ALLOWED_HOSTS`.
- [ ] `makemessages`/`compilemessages` round trip; `/bn/...` render test per page.
- [ ] Daily jobs digest command with saved searches seeded (dry run first).

## Findings from the 2026-12-11 testing pass

- Demo DB needed `migrate` after the new columns (reported as OperationalError
  `no such column: accounts_user.phone` on `/en/`); migrated and reseeded with
  `setup_demo`. Restart the dev server to pick up new templates/code.
- `DEBUG=False ./venv/bin/python manage.py check --deploy` — clean, no issues.
- `python manage.py send_job_alerts --dry-run` — runs, sends nothing in dry run.
- Full suite after implementation: 202 tests OK (quick related suites were run
  per batch; heavy/manual items above remain open).
- `docker build` attempted 2026-12-11: pip downloads on this network ran at
  ~50 kB/s and the build was canceled at 240s during dependency install (no
  code error reached). Re-run the Docker build on a faster network.
