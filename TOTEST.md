# To test properly (deferred heavy checks)

Quick related tests run during implementation; the items below need a fuller or
manual pass. Work through this list after implementation, then move findings
back into `TODO.md` as fix items.

## Manual / real-environment checks

- [ ] Real Windows 10 PC: `setup.bat` + `run.bat`, then register -> post job -> apply -> respond loop. (Static review only: bats create the venv, install requirements, copy .env.sample, migrate + setup_demo; no Linux-only paths. gunicorn in requirements is pure-Python and installs on Windows.)
- [ ] Real phone: tap the mobile header menu. (Emulated 390px touch tap via browser click toggles it: nav gains `show`, aria-expanded=true — so the reviews' scripted-tap failure does not reproduce under emulation. Real-device tap still to confirm.)
- [x] Mobile screenshots of logged-in seeker pages (emulated 390px: my-applications, favorites, job detail; employer dashboard/analytics also captured).
- [x] Label/alt audit (scripted, not a real screen reader): 19 key pages en+bn, logged in/out — 0 inputs without a label, 0 images without alt. Real screen-reader pass still to do by hand.
- [x] Bangla visual check (emulated): bn home/jobs/about viewed at 390px — no clipping, fonts render. Found and fixed: long About paragraphs were untranslated (multiline msgid parser bug in our apply script) and count lines used a pluralize filter msgfmt rejects — rewritten as {% plural %} blocktrans, translations unfuzzied.
- [x] Screenshot-check desktop + mobile (emulated): home, menu open, jobs, search, contact (styled button + subject field visible), FAQ (details open/close), dashboard (tables stack, actions visible), analytics, my-applications, favorites, job detail, bn about/jobs.
- [x] Light load sanity: dashboard/search/all-applicants/jobs under seeded volume (10 jobs, 30 seekers, 90 applications) — 5-8 queries each (throwaway test DB, 2026-12-11).
- [x] Real SMTP send for every wired mail type (verify, submitted, new application, status, filled, deadline) — all returned sent=1 via the Gmail SMTP config in .env, sent to the owner's address on file (2026-12-11).
- [x] Docker build and run: image built, container ran entrypoint (migrate + collectstatic + gunicorn 23), /healthz, /en/ and static all 200. Container and image removed after; the 2 dangling volumes on this machine are pre-existing WPAnchorBay ones (2026-11-24), left alone.
- [x] `docs/DEPLOY-FREE.md` dry run (local equivalent): fresh archive copy, migrate, collectstatic with DEBUG=False (278 files), createsuperuser, runserver /en/ /bn/ /healthz/static all 200 (SSL redirect on with DEBUG=False, as on the real HTTPS host). PythonAnywhere account creation itself not tested.
- [ ] Check the name "Sondhan" is not taken; confirm hero illustration licence. (2026-12-11: websearch blocked (402), DuckDuckGo bot-challenged, Bing top results show no conflicting job portal, sondhan.com does not resolve — inconclusive, needs a proper trademark/domain check. Source SVG found in Trash: Adobe Illustrator export with no licence/copyright metadata, so the licence still needs confirming from the original download.)
- [ ] Decide whether to push to GitHub; stop the dev server on :8000 when done (owner's server).

## Automated suites to run in full at the end

- [x] Full `./venv/bin/python manage.py test` once on final code. (202 tests OK; re-run at the end of each round.)
- [x] `manage.py check --deploy` with `DEBUG=False` and a real `SECRET_KEY`/`ALLOWED_HOSTS` — clean in the repo; in the dry-run copy it flags only the short test key (W009) and the console mail backend (mail.E001, expected on the free tier).
- [x] `makemessages`/`compilemessages` round trip (2026-12-11: re-extracted after the owner-review fixes, new strings translated, .mo recompiled, exit 0); `/bn/...` render test per public page in `tests/test_bangla.py`.
- [x] Daily jobs digest command with saved searches seeded: dry-run, then seeded run created the in-app notification and the deadline reminder email (throwaway test DB).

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
- Owner-review TODO items (contact form validation/honeypot/throttle, FAQ restyle, About leaked tag,
  footer logo cascade bug, employer "My resumes" 403 gating, glued count lines) — implemented and covered
  by `tests/test_todo_regressions.py` (ContactFormTests, OwnerReviewFixTests); checked off in TODO.md.
- A11y label/alt audit: clean on 19 pages (see checkbox note above).

- Contact/FAQ/About/footer/resume-gating/count-line fixes from today's owner review are done and tested
  (see TODO.md Done). Server processes cache templates and .mo files: restart the dev server after
  template or translation changes or you will see stale pages.
- Owner-review round 2 (footer icon, hide-on-scroll navbar, all-applicants upgrade, custom select +
  uniform 44px controls, self-contained emails, must-have/years matching): implemented, tested
  (212-test suite OK), measured control heights in browser = 44px single-line.
- Documents rebuilt: report docx+pdf (82pp, 212 tests, deployment chapter, Appendix C demo script),
  deck pptx (17 slides incl. deployment checklist, counts/limits corrected), proposal .md updated.
  Screenshot checks (emulated): footer logo/email alignment fixed and seen inline; contact button styled;
  FAQ details open/close; mobile dashboard tables stack with actions visible.
