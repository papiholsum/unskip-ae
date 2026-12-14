# Maintaining unskip-ae (public edition)

This is the public edition of the `unskip-ae` plugin, published from `papiholsum/unskip-ae`. It is generated from the
maintainer's private edition, with real client projects anonymized and the private reference library left out.

## Where things live

| What | Where | Survives updates? |
|---|---|---|
| The installed skill | Claude Code's plugin cache (the base directory shown when the skill loads) | No: replaced on every update. Never edit it. |
| Per-machine data | `~/.cache/unskip-ae` (`$UNSKIP_AE_HOME`): venvs, models, hardware profile, `learnings-local.md` | Yes |
| Project data | each project's `04_AE` folder, and Claude Code's project memory | Yes |

Models and tools are not in the repo. `scripts/setup.sh` downloads them into `$UNSKIP_AE_HOME` on each Mac: `setup.sh` (base),
`--measure` (measurement env and models), `--people` (people pass).

## Your own learnings

Corrections and style the skill learns on your Mac go to `$UNSKIP_AE_HOME/learnings-local.md`. Updates never touch that file, and
where it disagrees with the shared skill, your local file wins.

## Updates

Turn on auto-update for the `unskip-ae` marketplace in `/plugin` → **Marketplaces**. The skill also checks for a newer release at
the start of every job (`scripts/check_update.sh`). To update by hand: `claude plugin update unskip-ae@unskip-ae`.

## Releases

Releases are made by the maintainer and published here. Suggestions and fixes are welcome as GitHub issues.
