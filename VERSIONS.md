# Versions

The released disks, newest first. Only releases are listed here: what changed between them, step by step, is in `CHANGELOG.md` (64K) and `CHANGELOG_128K.md` (128K). The 64K and 128K builds are released as a pair on the same day, each as a GitHub release (tag `elite64-DATE`, `elite128-DATE`) that carries its disk, the commit and the SHA-256 in its notes. Releases come from `/release` (`.claude/skills/release/SKILL.md`).

| Date | Tags | Commit | What it is |
|---|---|---|---|
| 2026-11-30 | `elite128-2026-11-30` (pre-release, 128K only) | `cdbcdaa` | • Faster frames: the 3D view is drawn straight into the screen<br>• The station no longer distorts close up: filled faces are clipped, not squeezed into the view<br>• Exact line clipper: no more stray lines to the corners of the view<br>• Destroyed ships burst into a cloud of sparks<br>• Fixed: the station showed its hollow back when another ship was in view<br>• Fixed: docking showed an empty frame before the tunnel<br>• Thanks to Fessor for the feedback<br>• `build/elite128.dsk` from `make disk6128`, boot `RUN"ELITE128`, 6128 only. The 64K game is unchanged and was not released again. |
| 2026-11-23 | `elite64-2026-11-23`, `elite128-2026-11-23` (pre-release) | `fbcbb35` | First release pair. 64K: `build/elite64.dsk` from `make expanded`, boot `RUN"ELITE64`, a stock 464 or 6128. 128K: `build/elite128.dsk` from `make disk6128`, boot `RUN"ELITE128`, 6128 only. The loading screen shows 64 or 128. |
