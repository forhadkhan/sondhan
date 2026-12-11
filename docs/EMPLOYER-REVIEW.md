# Employer review of Sondhan

Date: 2026-12-11. Written from the employer's side of the desk: I logged in as the demo
employer (`employer@example.com`, Demo Tech Ltd), walked the whole employer journey, and
checked the same pages at a phone size (390 x 844). Bug checks that needed a write were run
inside a transaction that was rolled back, so no data changed.

## Verdict in one paragraph

The basic hire loop works: register as an employer, create a company, post a job, see
applicants ranked by skill match, accept or reject one with a note, and read simple counts
in analytics. It reads as a credible demo, not yet as a tool an employer would trust with a
live vacancy. Three things break that trust: draft, closed and expired jobs are public and
apply-able; editing a job silently wipes its responsibilities, requirements and salary range
and can never remove a skill; and I cannot see a candidate's CV, cover letter or phone
number, and am never told when someone applies. Details, evidence and fixes below.

## What an employer gets today

- Employer registration and login, with Edit Profile and Change Password in the account menu.
- Company profiles: create and edit (name, description, website, logo, industry, size,
  culture and benefits), shown on a public company page with open positions.
- Job posting: create and edit title, description, single salary figure, currency and period,
  required skills (up to 6, from the shared tag list), location, employment type, category,
  workplace type, experience level, openings, deadline, status (published, draft, closed)
  and linked company.
- Dashboard: my companies and my jobs tables with status, posted date, deadline, openings
  and applicant counts; Edit and Mark filled per job; pagination.
- Applicants: per-job list ranked best skill match first, with matched and missing skills
  shown; an all-applicants list filterable by status; an applicant detail page with skill
  match percentage; Contact by email (`mailto:`) and a Send response modal (accept or
  reject with a comment) that emails the candidate.
- Analytics: applications, pending, accepted and rejected per job, with totals.
- Mark filled, which takes the job off the public lists.
- A REST API for the same employer actions, for integrations.

## Issues found (worst first)

### 1. Draft, closed and expired jobs are public, and candidates can apply to them

Public lists only exclude filled jobs (`jobsapp/manager.py:8-9`, `unfilled()`), never
checking `status` or `application_deadline`. The job detail page does not check either
(`jobsapp/views/home.py:90-100`), and neither does the company page's job list
(`jobsapp/views/company.py:47`).

Verified live in a rolled-back check: a draft job, a closed job and a job whose deadline
passed ten days ago all appeared on `/en/jobs/` and all three detail pages returned 200.
So "Save as draft" publishes the job in effect, closing a role does not close it, and
candidates keep applying to dead roles. For an employer this is the worst bug in the app:
the status control on the posting form promises privacy it does not deliver.

### 2. Editing a job wipes responsibilities, requirements and the salary range

`CreateJobForm` includes `responsibilities`, `requirements`, `salary_min` and `salary_max`
(the form only excludes user, timestamps, slug and website,
`jobsapp/forms.py:10-13`), but the create and edit templates render no inputs for them
(`templates/jobs/create.html`, `templates/jobs/update.html`; confirmed on the live form,
whose field list has 15 labels and none of these). On edit, the missing inputs post as
empty, so every save blanks those fields.

Verified: editing the seeded "Junior Django Developer" job through the real edit view
(flagged success, redirect) left `responsibilities` and `requirements` empty and
`salary_min`/`salary_max` set to None. Any job created through the API or the seed loses
that content the first time the employer edits it in the UI. The empty sections then simply
vanish from the public listing (`templates/jobs/details.html:95-111`).

### 3. Required skills can be added but never removed

`CreateJobForm.save()` only ever adds tags (`jobsapp/forms.py:82-88`: `job.tags.add(...)`,
no removal), and the tags field is required, so an employer cannot even clear the list.

Verified: re-saving the seeded job with only its first skill selected left all four skills
(`python, django, sql, git`) on the job. An employer who fixes a wrong skill choice, or
broadens a role, silently fails: the skill match scores keep grading against the old list.

### 4. I cannot evaluate a candidate: no CV, no cover letter, no phone

- The applicant page always says "Resume file not attached" and tells me to email the
  candidate (`templates/jobs/employer/applied-applicant-view.html:60-63`), verified live.
  Candidates build resumes with the resume builder, but no resume is ever linked to an
  application, so I never see one.
- Applying is a single button that posts only the job id
  (`templates/jobs/details.html:120-126`, `jobsapp/forms.py:91-94`
  `ApplyJobForm.fields = ("job",)`). There is no cover letter, motivation text, expected
  salary, portfolio link or answers to my questions. `Applicant.comment` looks like it
  could hold the candidate's note, but it is the field my own response writes into.
- The candidate record has no phone field at all (`accounts/models.py`, profile form shows
  first name, last name, gender, skills, avatar). Email is the only contact route, and
  `mailto:` throws me out of the platform with no record of the conversation.
- The all-applicants page never shows skills: it reads
  `applicant.user.profile.tags.all` (`templates/jobs/employer/all-applicants.html:65-71`),
  a relation that does not exist on this user model, so the block renders nothing. The
  per-job page does show match and skills correctly.

### 5. My accept or reject decision cannot be changed or undone

Once I respond, the page shows a disabled "Response sent" button and no way back
(`templates/jobs/employer/applied-applicant-view.html:114-125`); the modal only exists for
pending applications. The three statuses (pending, accepted, rejected, hard-coded integers
in `jobsapp/models.py:155-171`) have no shortlisted, interview, offer or hired stages.

Related API trap: the REST status endpoint maps any status that is not 1 or 2 to 3
(rejected), `jobsapp/api/views/employer.py:111-112`, so a typo silently rejects a
candidate, and that endpoint sends no email (noted in `docs/ARCHITECTURE.md` section 7).
On the web path, if the candidate email fails, the failure is swallowed
(`jobsapp/notifications.py:30-32`) and I still see "Response was successfully sent".

### 6. I am never told when someone applies

Applying sends no notification to the employer: `ApplyJobView.form_valid`
(`jobsapp/views/home.py:143-152`) saves the application and stops. The designed emails
(`templates/emails/new_application.html`, `application_submitted.html`) exist but are not
wired (see `docs/ARCHITECTURE.md` section 7). There is also no "new" marker or unread
count anywhere in the dashboard, so I find applications only by remembering to look.

### 7. Posting salary is confusing and partly unreachable

There are two salary systems: a single `salary` figure (the only one the form shows,
prefilled with `0`, so I must clear it first; the template says minimum 1000 but the value
0 is what an untouched form posts) and `salary_min`/`salary_max`, which the form template
never renders (see issue 2). The public page prefers the single figure, so a range set via
API or seed is hidden behind a flat number. There is no validation that a range is ordered,
or that salary and openings are positive: the server accepts any integer (only the
deadline and the 6-tag cap are cleaned, `jobsapp/forms.py:62-80`).

### 8. Posting a first job is a dead end until a company exists

The company field is required (`jobsapp/forms.py:34-35`) but the job form offers no way to
create one inline; an employer with no company gets an unfillable form and must detour
through Dashboard, Create company, then start the job form again. Registration does not
help: it stores the company name and address in the first name and last name fields
(`accounts/forms.py:80-81`) but creates no `Company` profile.

### 9. Half the company profile cannot be filled in

The model and public page have a tagline, headquarters, cover image and LinkedIn/Facebook
urls (`jobsapp/models.py:57-71`, `templates/jobs/company/detail.html:42-44`), but
`CompanyForm` and both company templates only offer name, description, website, logo,
industry, size and culture benefits (`jobsapp/forms.py:110-121`). Headquarters appears on
my public page yet I can never type it. `is_verified` and `featured` exist with no employer
facing explanation of how they are earned.

### 10. Small breakages an employer hits directly

- `?status=abc` on all-applicants returns a 500 (uncaught `int()` conversion,
  `jobsapp/views/employer.py:196-197`). Verified live.
- All-applicants is unpaginated in practice: the view sets no `paginate_by`
  (`jobsapp/views/employer.py:182-198`), so the page grows without limit (the demo employer
  saw all 20 applications on one page) and the template's pagination never renders.
- The employer Edit Profile avatar upload cannot work: the form has no
  `enctype="multipart/form-data"` (`templates/jobs/employer/edit-profile.html:38`), and the
  field is oddly labelled "Company logo" on a user account (`accounts/forms.py:180`),
  duplicating the real company logo on the company profile.
- The job `website` (external apply URL) is excluded from the form
  (`jobsapp/forms.py:13`) yet the public page renders an "Apply link" when it is set
  (`templates/jobs/details.html:142-150`): the feature exists and is unreachable in the UI.
- Editing any field of a job whose deadline has passed fails validation, because the
  deadline cleaner rejects past dates even when I only want to fix a typo
  (`jobsapp/forms.py:70-74`); I must also extend the deadline to edit the listing.
- The submit button says "Save and publish" even when I chose the Draft status
  (`templates/jobs/create.html:191-196`).
- Mark filled has no confirmation and no undo, takes no count of how many of the openings
  were filled, and there is no delete for a job or a company anywhere (no routes in
  `jobsapp/urls.py:21-41`). Closing a job is only possible by opening the edit form and
  finding the status dropdown.
- The candidate's gender is shown on the applicant page
  (`applied-applicant-view.html:76-81`). Worth asking whether an employer needs it at
  decision time.
- `culture_benefits` is rendered with `|safe` on the public company page
  (`templates/jobs/company/detail.html:61`), so a compromised employer account could store
  script that runs for candidates. Low likelihood, worth removing.
- Every employer page is English only, including in the Bangla locale (known gap,
  `TODO.md` P1 bilingual and `docs/ARCHITECTURE.md` section 6). A Bangla-speaking employer
  gets an English dashboard.
- Dashboard applicant counts query per row (`dashboard.html:131`); harmless at demo scale.

## Mobile responsiveness (checked at 390 x 844)

How checked: emulated phone viewport with touch, signed in as the demo employer, measured
with page scripts and looked at screenshots of dashboard, all-applicants, create job and
analytics.

What works:

- No page-level sideways scrolling anywhere checked: `scrollWidth` equalled the 390px
  viewport on every page. The viewport meta tag is present (`templates/base.html:16`) and
  the navbar collapses to one panel.
- The job form stacks to one column with full-width fields and a full-width submit
  (`static/css/job-form.css:245-267`), and the applicant detail layout stacks
  (`static/css/employer.css:593-601`). Applicant cards stack one per row and read well.
- Header action buttons (Add position, Analytics, Create company) wrap full width.

What does not:

- Dashboard tables overflow inside their cards. The companies table measures 640px and the
  jobs table 717px inside a 356px card, so I must scroll sideways inside the card to reach
  the Applicants count and the Edit and Mark filled actions; the deadline column is cut
  mid-word in the screenshot. The key actions sit in the last column, which is exactly
  where a phone user will not look first.
- Analytics is worse: the 640px table hides Pending, Accepted and Rejected off-screen.
  The three numbers the page exists to show require a sideways scroll.
- The small ghost buttons (View, Edit, applicant counts) measure 36px tall, under the
  44px target the design system specifies (`docs/DESIGN.md` section 5).
- The all-applicants Filter button does not stretch to the field width (minor).
- The salary input opens prefilled with `0` on the phone form, so the first tap on that
  field edits a zero I never typed.

Suggestion: under 768px, turn the dashboard and analytics tables into stacked cards like
the applicant grid (title and status first, actions pinned visible), or drop low-priority
columns (Posted) and merge Deadline into the title cell. Keep the Actions column reachable
without horizontal scrolling.

## Features an employer would ask for next (priority order)

1. See the application itself: candidate CV (from the resume builder, or an upload at apply
   time), cover letter, and phone number on the applicant page. Without this I cannot shortlist.
2. Be told about new applications: email to the employer plus a new-applications count on
   the dashboard. The email templates already exist; wire them.
3. A real hiring pipeline: shortlisted, interview, offer, hired, plus the ability to change
   a decision and record interview time, place or link. Internal notes kept separate from
   the message sent to the candidate.
4. Job lifecycle controls in the dashboard: publish, close, reopen, duplicate (repost with
   the same details), delete, and auto-close at the deadline, with drafts truly private.
5. Applicant handling at volume: search by name or skill, filter by status and job together,
   sort by date or match, select several at once (accept, reject, export), and download
   the applicant list as CSV.
6. Candidate search: browse people with matching skills who have not applied (a talent
   pool), save promising profiles, and invite them to apply. This is the missing half of
   "skill-first hiring": today skills only rank people who already applied.
7. In-platform contact: message a candidate from the applicant page (or at least record
   that contact happened), instead of a bare `mailto:`.
8. Team accounts: invite a colleague or recruiter to manage the same company profile and
   jobs, since a company today belongs to exactly one user (`jobsapp/models.py:54`).
9. Posting quality of life: preview the public listing before publishing, "Save draft"
   button that says draft, an inline "create company" path from the job form, custom
   screening questions per job, and the missing form fields from issues 2, 7 and 9.
10. Insight beyond application counts: job views and apply conversion, applications over
    time, and a deadline-approaching reminder. `Job.is_featured` exists in the model with
    no employer-facing control or explanation.
11. Matching realism: synonyms (JS against JavaScript), must-have against nice-to-have
    skills, and years of experience. Today the score is an exact string overlap
    (`jobsapp/matching.py`), which is honest but brittle.

## Suggested fix order for the team

1. Make public listings respect status and deadline (issue 1), and stop the edit form from
   wiping hidden fields and from being unable to remove skills (issues 2 and 3). These
   three are small, mechanical fixes with clear tests.
2. Link a resume (and a phone number and cover text at apply time) into the applicant page
   (issue 4), and wire the new-application email to the employer (issue 6).
3. Add pipeline stages with reversible decisions (issue 5), then applicant search, bulk
   actions and CSV export.
4. Fix the employer profile upload, the `status=abc` crash and all-applicants pagination
   (issue 10), then the mobile table layout.
