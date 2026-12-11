# Job seeker review of Sondhan

Date: 2026-12-11. Written as a job seeker would experience the app: a fresh
graduate in Bangladesh, mostly on a phone, looking for a first job. I read the
seeker-facing code and templates, walked the live site at 390px and 360px
widths (guest view, plus the browser's signed-in employer session), and ran
the seeker flows with temporary draft, closed, expired and filled jobs inside
a transaction that was rolled back, so the demo database did not change.
Shared bugs already proven from the other side of the desk are cross-checked
against `docs/EMPLOYER-REVIEW.md` and
`docs/FRONTEND-TEST-REPORT-2026-12-11.md`; everything below is the seeker's
side of the same facts, plus what is missing entirely.

## Verdict in one paragraph

The core loop works: browse jobs, open one, sign up, apply in one click, then
track pending, accepted or rejected under My applications, with an email when
the status changes. It looks calm and trustworthy, and the phone layout is
genuinely good (Section 4). But as a seeker I would stall fast. Search is far
weaker than the home page promises, the "skill-first" match score is never
shown to me (only to employers), applying attaches no resume and no cover
letter, there are no job alerts or recommendations to bring me back, the
resume builder cannot be used on a phone and creating a resume crashes, dead
and draft jobs are public and apply-able, and most pages outside home and
login are English only. Half a portal: credible for a demo walkthrough,
missing the features that make a seeker stay.

## 1. What a job seeker gets today

- Browse without an account: home page with live counts, top 4 categories
  with open-job counts, latest 6 jobs, jobs posted this month; a jobs list
  (5 per page) filterable by category; a search page filterable by job
  title text, location text and category; a companies list filterable by
  industry text, a featured-companies page, and company pages with open
  positions.
- Job detail page: type, workplace, experience level, category, deadline,
  openings, salary (single figure or range, else "Negotiable"), skill tags,
  description, responsibilities and requirements, a short company blurb with
  links to the company page and website, and an apply button.
- Account: candidate registration (first and last name, email, password with
  strength meter and show/hide, gender radio), login with one generic error
  message, password reset and change by email, POST logout. Registration
  signs you in and lands you on the home page.
- Apply: one click on the job page. No form. A duplicate application is
  blocked with a message.
- Track: My applications with a status filter (pending, accepted, rejected)
  and status pills; an email on a status change, including the employer's
  comment.
- Save: a star on job cards toggles a favourite (POST plus CSRF, toast
  feedback); a Favorites page lists saved jobs with unfavourite in place.
- Profile: first and last name, gender (male or female), skills as one
  comma-separated text field (at most 30 skills, 40 characters each), avatar
  (intended: image up to 2 MB).
- Resume builder: 3 seeded templates, name your resume, edit in a visual
  builder on desktop, save automatically, list your resumes, download PDF.
- Language: an EN / BN switch that keeps the page and scroll position. Home,
  base chrome, login and register are translated; see Issue 6.
- Phones: sticky slim header with a full-width menu panel (open lists, no
  second tap), stacked cards, one-column search, 44px primary buttons.

## 2. Issues found (worst first)

Bugs 1 to 5 were re-verified from the seeker side in the rolled-back check.
Issues 1, 3 (in part) and 5 are also in `docs/EMPLOYER-REVIEW.md`; fix once,
benefit both sides.

### 1. Creating a resume crashes with a 500

Submitting the templates page form raises `NoReverseMatch`: `resume_cv/views.py:53,55`
reverse `resume_cv:builder` and `resume_cv:templates`, a namespace that is
never registered (`resume_cv/urls.py` is not included anywhere; the live
routes are `jobs:employee-resume-builder` etc. in `jobsapp/urls.py:52-59`).
Verified live: both the valid submit and the invalid submit raise
`NoReverseMatch: 'resume_cv' is not a registered namespace`. On the valid
branch the resume row is saved before the crash, so I get an error page for a
resume that now exists. The builder, saving and PDF download work once a
resume exists. Same finding as `docs/FRONTEND-TEST-REPORT-2026-12-11.md`.

### 2. Draft, closed and expired jobs are public, and I can apply to them

Public lists filter only `filled=False` (`jobsapp/manager.py:8-9`); status
and deadline are never checked. Verified with temporary jobs: a draft, a
closed and a past-deadline job all appeared on `/en/jobs/`, the home page and
the company page, every detail page returned 200, and a direct apply POST to
a filled job and to a draft job both created applications. `ApplyJobView`
(`jobsapp/views/home.py:126-152`) checks only "already applied". As a seeker
this means: secret drafts visible to anyone who guesses the list, dead roles
that still accept applications, and favourites that silently include filled
jobs with no badge on the Favorites page (verified). The fix is one public
queryset (published, not filled, deadline in the future) used by home, list,
search, company page and detail, plus the same guard in apply and favourite.

### 3. Applying twice shows two contradictory messages

Verified: applying a second time to the same job shows both "Successfully
applied for the job!" and "You already applied for this job" on the landing
page. Cause: `post()` adds the success message before `form_valid()` checks
for a duplicate (`jobsapp/views/home.py:128-148`). Small, but it is the one
message a seeker reads most carefully.

### 4. A wrong filter value crashes My applications

`/en/employee/my-applications?status=abc` raises `ValueError` (500, verified).
`jobsapp/views/employee.py:27-32` calls `int()` on raw query input. Same
pattern exists on the employer all-applicants page. Validate or ignore bad
values instead of crashing.

### 5. The profile photo upload never sends

The edit-profile form renders as `<form action="" method="post">` with no
`enctype="multipart/form-data"` (verified in rendered HTML; the template also
renders a `value` attribute onto the file input). The avatar file never
reaches the server, so the photo I "save" is not saved. Same form shape on
the employer profile page. See `docs/EMPLOYER-REVIEW.md`.

### 6. Bangla is real on home and login, English almost everywhere else

Verified live: `/bn/jobs/` heading still reads "Find a job you will love",
and `/bn/jobs/1/` shows English "Deadline", "Openings", "Salary",
"Description", "Requirements", "Back to jobs". Only `base.html`, `home.html`,
`login.html`, `lang_selector.html` and the flatpage template are translated;
job lists, search, detail, companies and all employee pages are English-only,
and no Python string (choices, form labels, flash messages) uses gettext.
Tracked as P1 in `TODO.md`. For a Bangladeshi seeker this is not polish: the
switch promises Bangla, then the actual job hunt is English.

### 7. Search does not do what the home page promises

The hero box placeholder says "Job title, keyword, company"
(`templates/home.html:458`), but `SearchView` matches only
`title__icontains` for position, plus location text and category id
(`jobsapp/views/home.py:51-62`). Verified: searching `position=seo` (a skill
on a listed job), `position=python` (a skill on two listed jobs) and
`position=Demo` (the only company's name) each return zero cards. Company
search has the mirror problem: it filters industry text only, so searching
the company name "Demo" finds nothing (verified). A seeker who types what
they want gets "No matching jobs" and no recovery: the empty state is text
only, with no clear-search or browse-all button in the box.

### 8. Filters are lost when paging

On the jobs list, pagination links are bare `?page=N`
(`templates/jobs/jobs.html:122` and following), dropping the category, so
page 2 silently resets the filter. On the search page the links keep
position and location but not category (`templates/jobs/search.html:122-152`),
and `SearchView` sets no `paginate_by`, so that pagination block never
renders at all and the count is just `jobs|length`. Picking a category on
page 1 and paging is the standard way to browse; it is broken in both places.

### 9. An employer signed in sees a dead end on the job page

With an employer session open, the job detail page renders neither an apply
button nor "Sign in to apply" (verified; `templates/jobs/details.html:153-171`
has no branch for a signed-in employer). Nothing explains why. A seeker
testing both roles, or an employer sharing a phone, hits a blank spot where
the action should be. Show a line such as "You are signed in as an employer"
or nothing at all with the aside hidden.

### 10. The resume builder is unusable on a phone

At widths of 768px and below, `static/js/custom-builder.js:193-196` covers
the builder with "Builder doesn't work on mobile" and a Back link. Most
Bangladeshi job seekers are on phones (Section 4), so the headline resume
feature is desktop-only, with no read-only preview, no simple text form and
no "finish on desktop" path beyond downloading a PDF of a resume they cannot
edit. The builder page also sets `user-scalable=no, maximum-scale=1.0`
(`templates/resumes/builder.html:8-9`), blocking pinch zoom. Separately:
template category chips on the templates page are plain `<span>` elements
that filter nothing (`templates/resumes/templates.html:35-40`), every
template is labelled Free or Premium but a Premium pick behaves like any
other with no explanation, and My resumes offers no delete, duplicate,
rename or default choice (verified in rendered page).

### 11. Company "Culture & benefits" is rendered with `|safe`

`templates/jobs/company/detail.html:61` outputs employer-entered text
unescaped, while description correctly uses `linebreaks`. A malicious or
careless employer can inject markup or script into a page every seeker
reads. Escape it like the description, or sanitise.

### 12. The 404 page is the unbranded Django default

Verified: an unknown URL returns 404 with no Sondhan branding (no
`404.html` template exists). Already tracked in `TODO.md` P1. A seeker
following an expired shared link lands on a bare technical page.

### 13. Smaller seeker-facing defects

- "Apply Now" on home job cards links to the job page, not to applying
  (`templates/home.html:641-642`). Honest label: "View job".
- Home category cards read "1 open jobs" (no pluralisation,
  `templates/home.html:600`), next to a stat box that can read "0 New This
  Month" on the demo data. Both look untested.
- Jobs and search cards show no salary and no deadline (verified), so the
  two facts a seeker triages by are missing until the detail page. Company
  pages show only the older single `salary` figure, never the min/max range
  (`templates/jobs/company/detail.html:77-79`), and the range renders with
  decimals ("BDT 20,000.00 - 30,000.00"). The model carries both a single
  salary and a range; seekers see whichever the employer happened to fill.
- A job with an external `website` shows both an "Apply link" in the aside
  and the internal apply button (`templates/jobs/details.html:142-166`).
  Two competing applies, unclear which one the employer sees.
- Favourite is an `<a href="javascript:void(0)">` with no `aria-pressed`
  state, and tooltips (`data-toggle="tooltip"`) do nothing on touch. The
  star itself has no padding or minimum size (`.job-favorite` is
  `font-size: 1.2rem` only, `static/css/jobs-browse.css:322-330`), roughly
  a 19px tap target vs the 44px standard used everywhere else.
- Registration requires gender, male or female only, before anything else
  (`accounts/forms.py:37,60-64`; choices in `accounts/models.py:7-10`), and
  the employer's applicant page then displays it. Seekers who do not fit
  those two options, or do not want to disclose, cannot finish signing up.
- After registering I land on the home page with empty skills and no prompt
  to add skills or build a resume (redirect is `success_url = "/"` in
  `accounts/views.py:25`, which also discards any `?next=` the login view
  honours). The match score that decides my ranking is 0 until I find the
  profile page myself.
- Home hero inputs have placeholders but no visible labels
  (`templates/home.html:457-463`); the jobs and search forms do this right.
- Job detail duplicates the apply form (main column and aside). On a phone
  both stack after the full description, so the only apply action sits
  below a long scroll (see Section 4).

## 3. What is missing that a job seeker expects

Ordered by how much each would change a seeker's week. None of these exist
in any form today (checked models, URLs and templates): no model backs job
alerts, notifications, follows, views history or recommendations.

### Would use immediately

1. **Filters and sorting on search.** Type (full-time, part-time,
   internship), workplace (remote, hybrid, on-site), experience level,
   salary minimum, posted within N days, closing soon, and skill tags;
   sort by newest, deadline nearest, salary highest. Today: title, location,
   category, in posted order, 5 per page. The job model already stores every
   one of these fields; only the form and querysets are missing. Filters must
   also survive pagination (Issue 8) with a visible active-filter summary and
   a Clear all control.
2. **Keyword search that matches the promise.** Search title, company name,
   skills and description, with autocomplete suggestions for titles,
   companies and locations as I type (the Tag and Company tables are small;
   a simple JSON endpoint over them is enough).
3. **My skill-match score, shown to me.** The matching engine exists
   (`jobsapp/matching.py`, matched/required percentage) but only employers
   see it, ranked. The home page card says "Every applicant gets a match
   score, so the best fits come first", which is true only from the
   employer's chair. Show the percentage plus matched and missing skills on
   the detail page and as a badge on cards, and a "Recommended for you" row
   on home for signed-in seekers. This is the tagline ("Skill-first hiring")
   made visible to the person it is about.
4. **A real apply flow.** Today one click applies with: no cover letter (the
   `Applicant.comment` field exists but the apply form only submits the job
   id, `jobsapp/forms.py:91-94`), no resume attached or selectable (the
   employer's page says "Resume file not attached" on every application),
   no preview of the profile being sent, and no confirmation screen.
   Seekers expect: optional cover note, choose a built resume or upload a
   PDF, quick preview, then confirm. Attaching the built resume also fixes
   the employer's dead-end box on their side.
5. **Withdraw an application.** My applications is read-only: no withdraw,
   no edit of the cover note, no re-apply. Applied to the wrong job? The
   only tool is emailing a stranger. Add withdraw (with the row kept, marked
   withdrawn) at minimum.
6. **Job alerts and an inbox.** Saved-search alerts by email (daily digest),
   a deadline reminder for saved jobs, and an in-app notification list.
   Today the only seeker mail is the plain-text status-change email
   (`jobsapp/notifications.py`); the designed `application_submitted` and
   `application_status` email templates exist but are unwired, and there is
   no "you applied, here is what happens next" message or employer comment
   visible inside My applications (the comment is in the email only).
7. **Skills picked, not typed.** Skills are one free-text comma field.
   Matching is exact after lowercasing, so "react.js" never matches a tag
   named "react" and "pythn" matches nothing, silently scoring me 0. Offer
   the existing Tag list as suggestions/chips (the employer form already
   picks from it), keep free text as a fallback.
8. **A profile an employer can act on.** There is no phone number (employers
   must email to ask), no location, headline, summary, experience,
   education, or portfolio links, and no completeness prompt. The separate
   resume builder does not feed the profile, and applications do not carry
   it. A seeker needs at least: phone, location, one-line headline, summary,
   links, and a completeness indicator that nudges toward skills plus a
   resume.
9. **Trust signals on companies.** `Company.is_verified` exists but is never
   rendered anywhere seeker-facing. Show the badge when set, show open-job
   counts on company cards, and show salary plus deadline for each open
   position on the company page (Issue 13).

### Would bring me back

10. **Similar jobs** on the detail page (same category or shared skills) and
    **more from this company** with the same facts as cards everywhere else.
11. **Share job** (copy link, message/email intent) and **print or save the
    job as PDF**. Sharing is how jobs travel in Bangladesh; today there is
    no share control at all.
12. **Recently viewed** jobs, so a browsing session can be resumed.
13. **Follow a company**: email when it posts. Cheaper than alerts to build
    on the same saved-search plumbing.
14. **Deadline urgency**: "Closes in 3 days" on cards and detail, an expired
    state instead of a live apply button (Issue 2), and sorting by closing
    date (item 1).
15. **Saved-job hygiene**: favourites show deadline and status, filled or
    expired saves are badged or cleared, and Apply sits on the favourite
    row. Today a filled job sits in Favorites indistinguishable from a live
    one (verified).
16. **Report a job** (scam, wrong details). Job portals live or die on
    trust; a one-line report form plus an admin queue stub is enough for a
    demo.
17. **Account basics**: change email, delete account, and email verification
    before applying. Registration currently takes any address at face value.
18. **Onboarding in three steps after signup**: skills (item 7), resume
    (build or upload), job preferences (type, workplace, location) feeding
    the alerts in item 6. Today signup drops a seeker on the home page with
    an empty profile (Issue 13).
19. **Help**: a short FAQ or hiring-tips page and a working contact route
    beyond the footer mailto. The footer email is the entire support system.
20. **Interview pipeline stages** (applied, shortlisted, interview, offer,
    rejected) shown as a timeline on My applications. Nice to have, and it
    needs employer-side stages first; listed here so the seeker view of it
    is planned, not bolted on.

## 4. Mobile responsiveness

Tested live at 390px and 360px widths on home, jobs list, search results,
job detail, companies, resume templates, about, and both language prefixes.
Method: horizontal-overflow scan of every element plus screenshots of home,
list, detail and the open menu.

### What works well

- **No horizontal overflow anywhere.** `scrollWidth` equalled the viewport
  width on every tested page at both widths, in English and Bangla.
- Home: hero search stacks title over location with the divider turning
  horizontal, button full width; stat cards go 2 by 2; categories 2 per row;
  how-it-works steps 2 per row; the hero illustration hides below `lg`
  instead of squeezing.
- The header collapses to one panel under the bar: 46px rows, account,
  register and language as open lists (identity block on sage, EN / BN
  segmented toggle with 40px segments), panel scrolls itself when taller
  than the viewport. Opened and screenshotted: it renders exactly as
  designed. (The automated tap did not toggle it while a scripted
  `element.click()` did; treat that as a test-harness artifact, but a real
  phone check is still worth 30 seconds.)
- Jobs list and search: the four-field search form becomes one column under
  768px and two columns on tablets; job cards reflow (logo and text first
  row, posted time, level badge and star on a second row) instead of
  crushing.
- Job detail: two columns become one under 992px, the aside loses its
  sticky position, the fact grid goes one-up on phones. Salary, deadline,
  openings and status stay readable.
- Employee pages: list rows wrap the status pill and action to a second
  row; the status filter goes full width. Auth card padding shrinks, the
  password rules stack, inputs stay 44px. Footer: four columns to two under
  992px to one under 576px. Resume grids: three to two to one columns.

### Mobile problems found

- **The resume builder is blocked entirely at 768px and below** (Issue 10):
  the single most phone-hostile screen in the app, aimed at the audience
  most likely to be on a phone.
- **Apply is buried on phones.** On the detail page the main apply button
  sits after description, responsibilities and requirements, and the aside
  duplicate stacks below it (Issue 13). A compact sticky bottom apply bar
  on small screens is the standard fix.
- **Tap targets under target size:** the favourite star is about 19px with
  no padding and relies on a hover tooltip (Issue 13); footer links measure
  23px tall; "Learn More" text links 19px. Main buttons and nav rows meet
  the 44 to 46px standard, pagination is 40px. Give the star a 44px box
  (icon centred) and footer links vertical padding.
- **Employee tabs stack into four full-width rows** (`static/css/employee.css:437-450`),
  roughly 150px of chrome before any content on My applications, Favorites
  and profile pages. A horizontally scrollable chip row would reclaim that
  space.
- **The builder page disables zoom** (`user-scalable=no, maximum-scale=1.0`),
  an accessibility failure on the page a low-vision seeker most needs to
  enlarge.
- **Resume templates page on phones** is fine as a grid, but the category
  chips there are inert spans (Issue 10): on a narrow screen they still take
  a full row and invite taps that do nothing.

## 5. Suggested fix order for the seeker side

1. Public-job visibility (Issue 2) plus apply/favourite guards: published,
   unfilled, deadline ahead, enforced in the apply endpoint too.
2. Resume create redirect (Issue 1): point both branches at the `jobs:`
   names, add a POST test for `ResumeCVCreateView`.
3. Duplicate-apply double message (Issue 3) and status filter validation
   (Issue 4): minutes each.
4. Profile form `enctype` (Issue 5).
5. Search truthfulness (Issues 7, 8): either search company and skills too,
   or change the placeholder; keep filters through pagination; paginate
   search results.
6. Seeker-side match score and missing skills (Missing 3), with tag-chip
   skill input (Missing 7).
7. Apply flow with cover note and resume attach (Missing 4), withdraw
   (Missing 5), employer comment shown in My applications (Missing 6).
8. Filters and sorting (Missing 1), saved-search alerts (Missing 6).
9. Bangla completion (Issue 6, already TODO P1) and branded 404 (Issue 12).
10. Mobile: sticky apply bar, 44px favourite target, chip-style employee
    tabs, and a phone-usable resume path (simple form or read-only preview
    with PDF download) instead of the hard block (Issue 10).

## 6. Evidence and limits

- Read first, in order: `PRODUCT.md`, `TODO.md`, `docs/ARCHITECTURE.md`,
  `docs/DESIGN.md`, then models, views, forms, templates and CSS for every
  seeker page named above.
- Live checks: guest pages and job detail screenshotted at 390px; overflow
  and tap-target scan at 390px and 360px across home, jobs, search,
  companies, templates, about, job detail, in EN and BN: no horizontal
  overflow on any page.
- Flow checks: Django test client against the demo DB inside a rolled-back
  transaction with the demo seeker (`rahim@example.com`) and temporary
  draft, closed, expired and filled jobs. Confirmed: dead jobs public and
  apply-able, duplicate-apply double message, `status=abc` 500, resume
  create `NoReverseMatch`, favourite on a draft succeeds, no deadline or
  salary on list cards, no profile phone or links fields, no resume
  delete/duplicate/rename, unbranded 404, search returning zero for skill
  and company terms.
- Not done: a real physical phone (the menu tap artifact above is why this
  matters), logged-in-seeker screenshots in the browser (its session was an
  employer account; seeker flows were covered by the test client instead),
  screen-reader passes, and load or performance testing.
- No app code was changed for this review. `db.sqlite3` is unchanged (the
  rolled-back transaction is the same method as `docs/EMPLOYER-REVIEW.md`).
