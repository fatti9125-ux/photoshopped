# JSFL script packs for Adobe Animate

Four open-source JSFL repos, copied in unchanged (their `.git` folders removed).
The combined how-to lives in the skill file
[`.claude/skills/vector-animation/SKILL.md`](../.claude/skills/vector-animation/SKILL.md).

| Folder | Source repo | Commit copied | License | Scripts |
|---|---|---|---|---|
| `AnJsflScript/` | https://github.com/rabit2022/AnJsflScript | `c2a7d98` | GPL-3.0 | 206 commands in `lib/` + dev tools (Chinese UI) |
| `Simtey-Animate/` | https://github.com/Simtey/Animate | `53adfe4` | MPL-2.0 | 20 production commands |
| `flash-jsfl-tools/` | https://github.com/markknol/flash-jsfl-tools | `00d1973` | none stated (originally code.google.com) | 27 library/timeline helpers |
| `Lhugueny-Lip-Sync-Helper/` | https://github.com/NotDaemonius/Lhugueny-Lip-Sync-Helper | `f29c8b6` | MIT | 1 lip-sync in-between command |

Each pack keeps its own `LICENSE`/`License` file. `flash-jsfl-tools` has no license
file, so treat it as personal-use only and don't redistribute it.

## Quick install (Windows, Animate 2024)

Commands folder: `%LOCALAPPDATA%\Adobe\Animate 2024\en_US\Configuration\Commands`
(macOS: `~/Library/Application Support/Adobe/Animate 2024/en_US/Configuration/Commands`).
The folder name varies by version and language. To get the exact path, open
**Window → Actions**, or create a temp `.jsfl` containing `fl.trace(fl.configURI)` and
run it with **Commands → Run Command…**, then add `Commands/` to the printed path.

1. Copy every `.jsfl` **and `.xml`** file from `Simtey-Animate/`, `flash-jsfl-tools/commands/`
   and `Lhugueny-Lip-Sync-Helper/` into that Commands folder, then restart Animate.
   They appear under the **Commands** menu.
2. Leave `AnJsflScript/` as a whole folder anywhere on disk. **Don't rename it**,
   because its scripts locate themselves by finding `AnJsflScript` in their path. In each
   Animate session, open an FLA, then run **Commands → Run Command… →
   `AnJsflScript/FirstRun.jsfl`**, then run the scripts you need from `AnJsflScript/lib/`.
