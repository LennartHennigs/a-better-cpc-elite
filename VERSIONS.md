# Versions

The released disks, newest first. Only releases are listed here: what changed between them, step by step, is in `CHANGELOG.md` (64K) and `CHANGELOG_128K.md` (128K). The 64K and 128K builds are released as a pair on the same day, each as a GitHub release (tag `elite64-DATE`, `elite128-DATE`) that carries its disk, the commit and the SHA-256 in its notes. Releases come from `/release` (`.claude/skills/release/SKILL.md`).

| Date | Tags | Commit | What it is |
|---|---|---|---|
| 2026-11-30 | `elite128-2026-11-30` (pre-release, 128K only) | `cdbcdaa` | Faster frames (the view is drawn straight into the screen), filled faces clipped so the station no longer distorts close up, exact line clipper, destroyed ships burst into a cloud of sparks, no wrong station face when another ship is in view, no empty frame before the docking tunnel. `build/elite128.dsk` from `make disk6128`, boot `RUN"ELITE128`, 6128 only. The 64K game is unchanged and was not released again. |
| 2026-11-23 | `elite64-2026-11-23`, `elite128-2026-11-23` (pre-release) | `fbcbb35` | First release pair. 64K: `build/elite64.dsk` from `make expanded`, boot `RUN"ELITE64`, a stock 464 or 6128. 128K: `build/elite128.dsk` from `make disk6128`, boot `RUN"ELITE128`, 6128 only. The loading screen shows 64 or 128. |
