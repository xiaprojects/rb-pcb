---
name: rb-pcb-commit
description: Guard and checklist for committing, pushing or publishing anything from the public rb-pcb repo, and for adding a new board folder - the commercial-folder check, staging by path, status wording, fabrication outputs, commit message. Use before every git add, commit, push or PR in rb-pcb, whenever the user says "commit", "push", "ship" or "publish", and when creating a new RB-xx board folder.
---

# Committing in rb-pcb (public repo)

The owner usually commits by hand. Commit only when asked.

## Hard stop: the commercial folder

`RB-02/rb02NavCore/` is commercial. It must never reach git: no files, no exports, no renders, no design details in
tracked files, commit messages, PRs or issues. Don't read inside it to write anything public.

1. Stage by explicit path (`git add RB-01/rb01hat/hardware/netlist.csv ...`). Never `git add -A`, `.` or `-f`.
2. Before each commit:
   ```bash
   git ls-files | grep -i navcore          # must print nothing
   git diff --cached --name-only | grep -i navcore   # must print nothing
   git diff --cached -- . ':!CLAUDE.md' ':!.gitignore' | grep -i navcore   # must print nothing (mentions in content)
   ```
   The root `CLAUDE.md` and `.gitignore` are the only files allowed to name the folder.
3. If anything matches: stop and tell the user before doing anything else. If it was pushed, say so at once:
   deleting it in a later commit leaves it in the history.
4. Never run `git clean -x` or `git stash -a/-u`. The folder isn't under version control, and those would delete it
   or sweep it into a stash.

## Content checks

- `git diff --cached --name-only | git check-ignore --no-index --stdin` prints nothing (`.claude/` and `docs/input/` stay out).
- `git diff --cached | grep -nE '^\+.*/home/[a-z]+/'` prints nothing.
- Shared rules: issue number in the message (`Refs #n`, no closing word before it) or "no requirement: text only"; a
  safety impact needs the owner's approval by hand.
- `docs/standards/` and `docs/certification/`: own words only, section numbers yes, copied text or tables no.
- Wording: never "verified", "approved", "flight-ready", "certified" or "ready to fabricate". Every board README keeps
  its real status line and the sentence that **the builder takes full responsibility for implementation and for
  review**.
- No Gerbers, drill files or `production/` output. No seller photos (`example/`). No `.kicad_prl`, backups or caches.
- Generated files are committed as the generator wrote them (never hand-edited): re-run the board's `make gen` /
  `make docs` so they match the source being committed.
- Gates green, at the baselines in the board skills (`rb01hat-change`, `protoboard-layout`).
- The commit doesn't mention personal data or sibling-repo internals beyond what the docs already say.

## Message

Short subject in the owner's style (`RB-01 EMS-HAT #1`, `EMS HAT for Protoboard #2`), then a body if useful, then
the `Co-Authored-By` line the session gives. Push only when asked. On `main`, ask before pushing directly.

## New board folder

`RB-xx/<board>/` with `README.md` (status + builder responsibility), `CLAUDE.md` (points to the root rules,
sources vs generated, gates), `Makefile` (`check` / `gen` or `docs`), `.gitignore`. Add a line for it to the root
`CLAUDE.md` Layout, and write a skill in `.claude/skills/` if it has its own workflow.
