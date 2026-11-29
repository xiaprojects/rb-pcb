# CLAUDE.md - rb-pcb

PCB reference designs for [RB-Avionics](https://www.rbavionics.com): one folder per product (`RB-xx/`), one subfolder
per board. The repository is public (`github.com/xiaprojects/rb-pcb`), and that includes this file.

## Rule 1: this is a reference design

This repository shall be used as a reference design. **The builder takes full responsibility for implementation and
for review.**

- Never describe a board as verified, approved, flight-ready, certified or ready to fabricate. Report only what was
  actually done, and say what wasn't.
- A clean ERC, DRC or validator run proves the design data is consistent. It doesn't prove the circuit works.
- A board's public README states its real status. Keep that, and the builder's responsibility, when you edit one.
- Fabrication outputs (Gerbers, drill files) stay out of git.

## Rule 2: `RB-02/rb02NavCore/` never reaches this repository

That folder is available only under a commercial agreement. It must never be pushed here.

- **Nothing from it goes public**: no files, exports, renders or extracts, and no design details in tracked files,
  commit messages, PRs or issues. This file and `.gitignore` name the folder, and that is all the public repo says.
- `.gitignore` blocks the folder and any file named after it, but `git add -f` bypasses that. Never force-add.
  `.claude/settings.json` denies the usual forms in Claude sessions only, so it doesn't replace this rule.
- Stage files by path, and run this before every commit. It must print nothing:

  ```bash
  git ls-files | grep -i navcore
  ```

- If anything from it gets staged or committed, stop and tell the user before doing anything else. If it was pushed,
  say so at once: a later commit that deletes it leaves it in the history.
- The folder has no version control here, so git is not its backup. `git clean -x` would delete it for good, and
  `git stash -a` would sweep it into a stash. `.claude/settings.json` denies both commands.
- A fresh clone or a `git worktree` doesn't contain it.

## Layout

```
.gitignore              commercial block, KiCad, Python, OS clutter, personal Claude settings
.claude/settings.json   denies force-add, git clean and git stash in Claude sessions
RB-01/rb01hat/          RB01HAT: Raspberry Pi 5 sensor HAT (README.md, CLAUDE.md)
RB-01/rb01emshat_protoboard/  RB01HAT Rev 0 on the red Proto HAT: placement, wiring, 3D model (README.md, CLAUDE.md)
RB-02/rb02NavCore/      commercial and git-ignored; its CLAUDE.md exists only where the board is licensed
```

## Working here

- Read the board's `README.md` and `CLAUDE.md` first. Run commands from the board's folder.
- Change the source, not the output. Never hand-edit generated files (`docs/generated/`, KiCad files built by a script).
- Sibling repos such as `rb-ems-go` and `rb-esp` are read-only from here. Record what they need in the board's docs.
- Toolchain: KiCad 9 with `pcbnew` on the system Python, numpy, Pillow and a C compiler.
- Several sessions may work in this checkout at once. A generator rewrites the KiCad files in place, so a check run
  during a regeneration reads a half-built board and fails falsely. Re-run it once the generator has finished.
