# Sondhan: design system

> **Keep this file current.** It is the visual contract. If you change a token, a component rule or a page pattern in
> `static/css/custom.css` or a template, change it here in the same commit. `PRODUCT.md` says *why* (users, purpose,
> tone); this file says *how it looks*. Architecture: `ARCHITECTURE.md`. Last reviewed: 2026-12-11 (TODO implementation).

## 1. Brand

- **Name:** Sondhan. **Tagline:** "Skill-first hiring". Universal job site (teaching, design, sales, tech, ...): never
  show developer-only wording, tags or imagery on shared surfaces.
- **Tone:** calm, clear, trustworthy, professional without being cold. Short honest copy, no filler or marketing fluff.
- **Logo:** `static/img/logo.svg`, mark only `logo-mark.svg`, favicon `favicon.svg`. Do not recolour or restyle.
- **Presentation rule:** the demo must look like a deployed product (real-looking data, no "demo", "lorem" or
  "final year project" text in the app).

## 2. Colour (tokens live in `:root` of `static/css/custom.css`, prefix `--sd-`)

| Token | Value | Use |
|---|---|---|
| `--sd-primary` / `-hover` | `#0B6E4F` / `#095A41` | primary buttons, links, active nav, key accents (white on it 6.2:1) |
| `--sd-accent` | `#F4A300` | saffron: the single highest-emphasis CTA, small highlights, nav hover background (16% tint) |
| `--sd-accent-text` | `#8A5A00` | saffron-family text on light surfaces (5.6:1). Never use `#F4A300` for body text |
| `--sd-ink` | `#14231C` | headings, strong text, dark footer |
| `--sd-body` | `#3B4A43` | body text |
| `--sd-muted` | `#5B6B63` | secondary text, meta |
| `--sd-paper` | `#F6F4EC` | page background |
| `--sd-sage` | `#DDE9E1` | soft emerald tint: icon tiles, chips, illustration background |
| `--sd-surface` | `#FFFFFF` | cards, inputs |
| `--sd-border` | `#D5DDD7` | 1px borders, dividers |
| `--sd-danger` | `#B3261E` | errors |

Rules: no new brand colours; no purple, no heavy gradients (the only gradient is the emerald CTA band); text contrast
at least 4.5:1; status colours: published green, pending saffron, closed grey. One status pill class per state (dashboard, home badges and application badges use the same success/warning/neutral/danger mapping).

## 3. Typography

- **Fonts (self-hosted, `static/css/fonts.css`, variable `--font-sans`):** Inter for English, Noto Sans Bengali for
  Bangla. No CDN fonts. The hero SVG is an `<img>` and cannot load web fonts, so its text uses Segoe UI / Arial.
- **Scale:** h1 `clamp(2rem, 4vw, 2.75rem)` weight 800; h2 `clamp(1.625rem, 2.6vw, 2rem)`; h3 1.25rem; h4 1.125rem;
  body 1rem / 1.6; small 0.875rem; eyebrow 0.75rem. Heading line-height 1.2 to 1.3. Paragraph max width 65ch.
  Tabular numbers on stats, tables and badges.
- **Case:** headings, buttons, job titles, nav and badges in **sentence case**. Small uppercase with tracking only for
  eyebrow labels (at most 12px, tracking at most .06em). Never ALL-CAPS headings (the theme forces them; our overrides undo it).
- **Bangla:** body line-height 1.7, headings 1.35; `html[lang="bn"] *` forces `letter-spacing: normal` and
  `text-transform: none` because tracking breaks conjuncts. Do not remove that rule.

## 4. Spacing, shape, depth, motion

- 8px grid (`--sd-space-1..`). Section padding `clamp(48px, 7vw, 88px)`. Container 1170px. Card padding 20 to 24px.
- Radius: 8 (controls), 12 (cards), 16 (large panels). Shadows: `--sd-shadow-1` resting, `--sd-shadow-2` hover or popover.
- Borders 1px `--sd-border`. Motion: 150 to 200ms (`--sd-ease`) on hover and focus; do not gate it on reduced-motion.

## 5. Components (shared rules in `custom.css`; page CSS must reuse them, not redefine)

| Component | Spec |
|---|---|
| Buttons | 44px high, radius 8, weight 600, sentence case. Primary emerald, secondary outline emerald, saffron only for the one top CTA per page |
| Form fields | height `var(--sd-control-h)` = 44px (token in `:root`), border-box, 1rem/1.5, 1px border; on focus the border turns emerald and the background lightens (no glow ring); errors red text + border. Textareas: 120px minimum (200px for long job/company text in the job form); multi-selects keep a 44px minimum and grow with chips. Checkboxes/radios, file inputs and the resume builder editor are exceptions |
| Selects | One component in `custom.css` on the native `<select>` (never replaced by a custom widget): 44px, one chevron (never an arrow), neutral hover border, emerald `focus-visible` outline, grey disabled, red invalid; `multiple` has no chevron. Page stylesheets keep only width/layout for selects. Language toggles use the same border/radius/hover/sage/focus language at the navbar's 40px row height |
| Focus (keyboard) | links and buttons get a visible `:focus-visible` outline |
| Cards | white, radius 12, border + `--sd-shadow-1`, hover lift to `--sd-shadow-2` |
| Badges / pills | sentence case, 12px, radius pill; meta chips for location, type, workplace; tag chips for skills |
| Tables | light header (12px small caps allowed), row hover, scroll inside the card on small screens |
| Pagination, alerts, breadcrumbs | one style each in the "Design system" block |
| Navbar | one slim sticky bar (68px, 60px on small screens): translucent white (`rgba(255,255,255,.95)` + blur) over a single hairline (`--sd-border`), no shadow. Logo left; three page links (Jobs, Companies, Resume builder) next; right side holds Language (globe + current code `EN`/`BN`), then Login, then one filled emerald Register button (guests). Links are 40px rows, sentence case; hover/focus and the current page (`aria-current="page"`) get emerald text on `--sd-sage`. Menus are white cards (radius 12, `--sd-shadow-2`, 264px min) with 40px items, muted icons that turn emerald on hover, and one chevron-down per toggle (rotates when open). Signed in: avatar (image or two initials), name and chevron open a right-aligned card headed by an identity block (avatar, full name, Employer/Candidate); dashboard links with icons, then a POST Logout. Under 992px the bar drops one full-width panel below it as an overlay (the bar keeps its 60px height and the logo row never shifts; the panel scrolls itself when taller than the viewport), with 20px side insets so the logo breathes: 46px rows separated by one hairline each, page links carrying a right-aligned chevron, and the account, register and language menus rendered as open lists (identity block on sage; language last at the foot of the panel, set off by a hairline, as one row with a "Language" label and an English | বাংলা segmented toggle (roomy 40px segments, active segment filled emerald)) so nothing needs a second tap. The toggler is a 44px button whose bars turn into a close mark. |
| Footer | dark ink (`--sd-ink`) band: brand block (mark + Sondhan + one-line description), then Explore, For job seekers and For employers columns; muted sage-grey links (`#B7C4BD`, 9:1) that turn saffron on hover/focus, white sentence-case headings. The support email sits in the bottom bar (right, with its envelope icon; stacked centred under 576px), separated by a faint white hairline from "(c) year Sondhan." on the left. Four columns on desktop, two under 992px (brand spans both), one under 576px. |
| Empty states | icon + one sentence + one action |
| Icons | inline Lucide SVG in the navbar and footer chrome (ISC paths embedded in the templates, never loaded from a CDN); bundled Font Awesome elsewhere; no emoji; chevrons (not arrows) for direction |

## 6. Page patterns

- **Home:** hero (headline left, SVG `static/img/hero-skill-match.svg` right, 580px max), search box with a divider
  between job title and location (`.field-divided`), stat cards overlapping the hero bottom, feature cards, categories,
  latest jobs, emerald CTA band (`section.section-divider`) with a saffron button, how-it-works, journey block.
- **Lists (jobs, companies):** page title + one-line subtitle, filter card (4 fields incl. Search button), result count,
  stacked cards with logo, title, company, meta chips, skill tags, posted time, action.
- **Detail pages:** breadcrumb, header card, two columns (content, summary + apply).
- **Auth and register:** centred card, role toggle at the top (both pages share it), footer link with 2rem space above
  (`.auth-page .auth-card .auth-footer`). No social login buttons. Employee onboarding after registration is a
  three-step page (skills/phone/location, resume, preferences) honouring a safe `?next=`.
- **Dashboards:** stat tiles, table in a card, status pills. Under 768px employer tables stack into card-like rows
  (title and status first, actions visible without sideways scroll); ghost buttons and favourite stars are 44px;
  pagination is 44px; footer/in-text links carry vertical padding; employee tabs become a horizontally scrollable
  chip row. Job detail has a sticky mobile apply bar. The resume builder on phones shows preview + PDF download
  instead of a dead end. Filter forms carry visible labels, an active-filter summary and Clear all; empty states
  offer clear-search/browse-all actions.

## 7. Illustration and imagery

Flat vector, emerald, saffron, ink and sage only. The hero person, desk, laptop and chair come from the reference
file `~/Downloads/20822846_NA_October_10.svg` (a DrawKit-style pack), recoloured to the palette: confirm its licence
before any public release (TODO.md). Tags in the illustration are universal (Teaching, Design, Sales). Raster exports
follow the global image rules (render 4x, box-reduce, PNG when small).

## 8. Do and don't

- Do reuse tokens and shared rules; add a rule to `custom.css` only when it will be used by two or more pages.
- Do translate every new string (`{% trans %}`) and look at the page in `/bn/` too.
- Do keep one primary action per screen.
- Don't edit `style.default.css` (minified theme); override it.
- Don't add emoji, social-login buttons, "Final year project." or upstream names to the app.
- Don't use saffron for text on light backgrounds; use `--sd-accent-text`.
- Don't use em dashes in copy (owner rule, 2026-12-11); use commas, colons or full stops instead. A hyphen
  `-` is fine as a placeholder for a missing value.

## 9. Email templates

- Location: `templates/emails/`. `base.html` is the shared skeleton; each type fills its blocks
  (preheader, icon, eyebrow, heading, content, call to action, footer note). The header mark is a CSS tile (emerald rounded square with an "S" glyph) plus the wordmark —
  every mail is fully self-contained with zero fetched assets, so it renders the same from localhost
  or any host. There is no hosted-logo branch and no `logo_url` variable.
- Layout: one 600px white card (radius 16, 1px `--sd-border`, 4px emerald top rule) on `--sd-paper`, built from
  tables with inline styles (email clients ignore linked CSS). Header: logo mark + "Sondhan" left,
  "Skill-first hiring" right. Footer: sign-off, `support@sondhan.test`, automated-message line.
- Type: Inter with Segoe UI/Arial/Noto Sans Bengali fallback (no webfonts, no CDN). H1 25px/700 `--sd-ink`
  sentence case; eyebrow 12px uppercase `--sd-primary` (the one allowed uppercase); body 16px/1.6 `--sd-body`.
- Components: detail box (paper fill, hairline rows, muted 12px labels, 600 ink values); status pill
  (Accepted sage/emerald, Rejected `#F9E8E6`/`#B3261E`, Pending `#FCF0D9`/`--sd-accent-text`);
  one emerald button per email (radius 8, 13px/24px padding) plus a pasted-link fallback line where the
  link matters (verify, reset); note boxes (saffron-tinted expiry, red-tinted security warning). Small
  print is 12px: the footer note and the closing line under the button. Icon tiles (CSS tiles with a glyph, never fetched assets or SVG, which several clients strip) sit
  beside the heading block. Under 620px wide the card padding shrinks, the tagline hides and the button centres.
- Types: `verify_email`, `password_reset`, `password_changed`, `application_submitted`, `new_application`,
  `application_status` (accepted/rejected/pending branches, employer comment block), `job_filled`,
  `deadline_reminder`. Common context: `site_url`, `support_email`, `recipient_name`;
  the rest is per type (URLs, job/company, `status_key`/`status_label`, `match_percent`/`matched_skills`).
- All types are wired with `.txt` + `.html` multipart parts (`verify_email`, `password_reset` plus subject,
  `password_changed`, `application_submitted`, `new_application`, `application_status`, `job_filled`,
  `deadline_reminder`). The web pages live in `templates/registration/` in the auth-card style. Templates must
  render correctly with `render_to_string` and no static-file or network dependency.
