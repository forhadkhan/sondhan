# Test plan and results

Run on Linux (Python 3.12, Django 6.1.4, SQLite) on 2026-12-11 after the TODO P0/P1/P2 implementation: `Ran 212 tests ... OK`. Not run on Windows. Manual/heavy checks are tracked in `../TOTEST.md`.

## Summary

- Upstream project before our changes (baseline): `Ran 50 tests ... FAILED (errors=2)`. The two errors are upstream bugs: the
  tests ask for a fixture file (`accounts_initial_data.json`) that upstream deleted. We removed that reference.
- This project: 212 tests, last full run 2026-12-11 (`Ran 212 tests`, `OK`). The 2026-12-11 reviews added
  `tests/test_todo_regressions.py` (35 tests): live-job scope, security bundle, resume create, malformed-input
  handling, API hardening, pipeline reversibility/withdraw, health/robots/sitemap.

Automated tests are in `tests/`. A case is "pass" when the test named below passes in the 202-test run.
Cases M1-M8 are manual HTTP checks made with `curl` against `runserver`.

## Automated cases

| ID | Feature | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| T1 | Skill match | Compare applicant skills with job tags: full, partial, none (`test_full_partial_and_no_match`) | 100%, partial %, 0% | as expected | pass |
| T2 | Skill match | Skills typed with upper case, spaces, empty items (`test_parse_skills_ignores_case_spaces_and_empty_items`) | Cleaned list | as expected | pass |
| T3 | Skill match | Job has no tags (`test_job_without_skills_shows_not_available`) | "not available", no crash | as expected | pass |
| T4 | Skill match | Open applicant list (`test_applicant_list_shows_score_and_order`, `test_rank_applicants_sorts_best_first`) | Score shown, best first | as expected | pass |
| T5 | Skill match | Another employer opens the list (`test_other_employer_cannot_see_applicants`) | 404 | as expected | pass |
| T6 | Skill match | Job seeker or anonymous user opens the list | Refused or sent to login | as expected | pass |
| T7 | Profile skills | Save too many or too long skills (`test_too_many_skills_rejected`, `test_oversized_skills_rejected`) | Form error | as expected | pass |
| T8 | Status email | Employer accepts an applicant (`test_status_change_sends_one_email_to_applicant`) | One email to the applicant | as expected | pass |
| T9 | Status email | Same status with a comment (`test_same_status_with_comment_sends_message_email`) | Message email sent | as expected | pass |
| T10 | Status email | Rejection (`test_rejection_email`) | Rejection email | as expected | pass |
| T11 | Status email | Invalid status, other employer, job seeker | Refused, no email | as expected | pass |
| T12 | Analytics | Two jobs with mixed statuses (`test_counts_per_job_and_totals`) | Correct counts and totals | as expected | pass |
| T13 | Analytics | Order (`test_most_applied_job_first`) | Most applied first | as expected | pass |
| T14 | Analytics | Job seeker, anonymous, employer with no jobs | Forbidden, login, friendly empty text | as expected | pass |
| T15 | Passwords | Settings (`test_all_four_validators_are_enabled`) | 4 Django validators on | as expected | pass |
| T16 | Passwords | Weak: short, common, numeric, similar to email (`test_weak_passwords_are_rejected`, `test_password_similar_to_email_is_rejected`) | Rejected | as expected | pass |
| T17 | Registration | Valid employee, employer; hashed password | Account created | as expected | pass |
| T18 | Registration | Empty fields, mismatch, duplicate email, over 128 characters | Form errors, nothing saved | as expected | pass |
| T19 | Login | Right password; wrong password; unknown user; empty fields; inactive user | Only the right one logs in | as expected | pass |
| T20 | Login | `next` to same site / to another site | Followed / ignored | as expected | pass |
| T21 | Bangla | `/bn/login/`, `/bn/` (`tests/test_bangla.py`) | `lang="bn"`, Bangla text; English default | as expected | pass |
| T22 | Bangla | Language menu, compiled catalogue | Native names, `.mo` loads | as expected | pass |
| T23 | Demo data | Run `setup_demo` twice (6 tests in `test_setup_demo.py`) | 10 users, 1 company, 5 jobs, 8 seekers, 19 applications (12 pending, 4 accepted, 3 rejected), scores 100/75/50/25/0 for the Django job, no email, no duplicates | not in the recorded run | not run again |
| T26 | Branding | Product name, footer, logo files, admin titles, status email sender, palette defined once, contrast (10 tests in three classes of `tests/test_branding.py`) | Sondhan everywhere, no upstream name or contact, old blue gone | not in the recorded run | pass (2026-11-24 full run) |
| T24 | Upstream | The 50 upstream tests (models, forms, views, API) | Still pass | as expected | pass |
| T25 | Home page | `/en/` and `/bn/` (4 tests in `tests/test_home_page.py`) | Removed claims absent, real counts and categories, Bangla hero, empty database works | not in the recorded run | not run again |
| T27 | Fonts | Font files in `static/fonts` (`test_font_files_are_bundled`) | Inter (latin, latin-ext) and Noto Sans Bengali as `.woff2` | not in the recorded run | pass (2026-11-24 full run) |
| T28 | Fonts | `static/css/fonts.css` (`test_fonts_css_names_both_families`) | Names Inter and Noto Sans Bengali, Bangla set on `html[lang="bn"]` | not in the recorded run | pass (2026-11-24 full run) |
| T29 | Fonts | CSS and templates (`test_no_old_fonts_or_external_font_calls`) | No Montserrat, no Roboto, no Google Fonts call | not in the recorded run | pass (2026-11-24 full run) |
| T30 | Fonts | Bangla text spacing (`test_bangla_keeps_letter_spacing_normal`) | Letter-spacing normal in Bangla so conjuncts stay joined | not in the recorded run | pass (2026-11-24 full run) |

| T31 | Live-job scope | Draft/closed/expired/filled jobs in lists, detail, apply (web+API) | Invisible or 404, apply rejected; owner still sees own | as expected | pass |
| T32 | Security | Stored XSS in culture_benefits, role escalation, company scoping, featured/filled tampering | Escaped, role unchanged, other company rejected, flags stay off | as expected | pass |
| T33 | Resume create | POST to resume create (valid + inactive template) | Redirect to builder; inactive rejected | as expected | pass |
| T34 | Malformed input | `category=abc`, `status=abc`, `job_id=abc`, API `company=abc` | 200 empty (web) / 400 (API), never 500 | as expected | pass |
| T35 | API hardening | Weak/long passwords, missing gender, bad role, case-variant email, anonymous job payload, token claims | Rejected where required; public payload has no email/gender | as expected | pass |
| T36 | Pipeline | Withdraw, reversible response, unknown API status code | Withdrawn; status can move again; unknown code 400 | as expected | pass |
| T37 | Deploy surface | `/healthz`, `/robots.txt`, `/sitemap.xml`, branded 404 | 200s, sitemap lists live jobs only | as expected | pass |
| T38 | Bangla | Every public `/bn/...` page renders Bangla text | Bangla heading/labels present | as expected | pass |

## Manual HTTP checks (`runserver`, curl, demo accounts)

| ID | Page | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| M1 | Home `/en/` | GET | 200 | 200 | pass |
| M2 | Login `/en/login/` | GET | 200 | 200 | pass |
| M3 | Job list `/en/jobs/` | GET | 200 | 200 | pass |
| M4 | Bangla home `/bn/` | GET | 200 | 200 | pass |
| M5 | Login as `employer@example.com` | POST with CSRF token | 302 redirect | 302 | pass |
| M6 | Job detail, employer dashboard | GET after login | 200 | 200, 200 | pass |
| M7 | Applicants for the job, `/en/employer/dashboard/applicants/1/` | GET as employer | 200 with scores | 200, scores 100%, 50%, 0% (earlier demo data, 3 applicants) | pass |
| M8 | Analytics, `/en/employer/dashboard/analytics/` | GET as employer | 200 with table | 200, table present | pass |
| M9 | Apply, `/en/apply-job/1/` | POST as `karim@example.com` | 302 redirect | 302 | pass |
| M10 | My applications | GET as job seeker | 200 | 200 | pass |

## Memory (proxy, not Windows)

`runserver` resident memory on Linux: about 83 MB after the checks above (limit we set: 250 MB).
Windows uses different memory, so treat this only as a rough guide. Measure it on the real machine with Task Manager.

## Not tested

Windows 10, a real mail server, Bangla visual rendering in every browser (automated string checks only),
load or many users, Docker build/run, screen-reader and real-phone passes. See `../TOTEST.md`.
