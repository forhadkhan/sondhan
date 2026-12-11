# AGENTS.md: rules for anyone (human or AI) changing Sondhan

Sondhan is a Django 5.1 demo job portal (final-year project). Read, in order: `../README.md` (folder map), `PRODUCT.md` (why), `docs/ARCHITECTURE.md` (how it is built),
`docs/DESIGN.md` (how it looks), `TODO.md` (what is left, prioritised). Goal: fully functional and *presented as
deployment-ready* (still a demo, still Windows 10 friendly).

## Standing rules
1. **Keep the notes current.** If a change touches apps, models, URLs, settings, templates, static assets, i18n or
   tooling, update `docs/ARCHITECTURE.md` (and `docs/DESIGN.md` for anything visual) in the same commit. If it finishes or creates work, update `TODO.md`
   (delete finished items from "Next" and add one line to "Done" with the commit hash, keep Done to about 15 lines; add every new "next" item there, nothing lives only in chat).
2. **Demo project:** it must work and look professional; exhaustive testing is not required, but
   `./venv/bin/python manage.py test` must pass before a commit.
3. **Windows 10 must keep working:** no packages that need a compiler, no Linux-only paths or shell in project code.
4. **Translations:** every new user-visible string uses `{% trans %}` or `gettext`, with a Bangla entry in
   `locale/bn/LC_MESSAGES/django.po`; recompile the `.mo`.
5. **Styling:** use the `--sd-*` tokens and shared rules in `static/css/custom.css`; do not edit the minified
   `style.default.css`; sentence-case headings; keep the Bangla letter-spacing reset.
6. **Branding:** name Sondhan, tagline "Skill-first hiring". No "Final year project." text in the app, no social login buttons, no emoji in UI.
7. **No network at runtime.** Today toastr, select2, TinyMCE and two IE shims still load from CDNs (TODO P0); never add another.
8. **Commits:** small, lowercase conventional (`feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`),
   no tool attribution lines.
9. **Secrets** never go into tracked files.
10. **Never claim what is not built.** The presentation says deployment-ready; every claim in it must be something that
    was built and run (see TODO.md, deployment items).
11. After app changes, the documents in `../report`, `../proposal`, `../presentation` may be stale; note it in TODO.md.

## Owner's working rules (Forhad)
- Use Haiku or Sonnet for sub-agents; do not use Opus or Fable on this project.
- All documents are .docx plus PDF (rebuild scripts in `../tools/`); nothing is published to the cloud or GitHub
  without his word; artifacts are local files.
- A new request that arrives mid-task is added to `TODO.md` and done after the current task.
- Test sites use admin / password locally only. Never put secrets in tracked files.
- Delete worktrees, scratch copies and test servers you create; the dev server on :8000 is Forhad's to stop.

## Quick commands (from `sondhan/`)
- Run: `./venv/bin/python manage.py runserver` (restart after template edits; static files are live)
- Test: `./venv/bin/python manage.py test`
- Demo data: `./venv/bin/python manage.py setup_demo`
- Translations: `makemessages -l bn`, edit the `.po`, `compilemessages`
- Zip: `git archive --format=zip --prefix=sondhan/ -o ../sondhan.zip HEAD`
