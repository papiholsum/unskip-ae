#!/usr/bin/env bash
# check_update.sh: compare this copy of unskip-ae with the latest release on GitHub.
# exit 0 = up to date or check skipped (offline / no GitHub access); exit 10 = a newer release exists.
set -u
REPO="${UNSKIP_AE_REPO:-papiholsum/unskip-ae}"
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ver() { grep -m1 -E '^## [0-9]+\.[0-9]+\.[0-9]+' | sed -E 's/^## ([0-9]+\.[0-9]+\.[0-9]+).*/\1/'; }
LOCAL=$(ver < "$SKILL_DIR/CHANGELOG.md")
if ! command -v gh >/dev/null 2>&1; then echo "update-check: skipped (gh not installed); local $LOCAL"; exit 0; fi
REMOTE=$(gh api "repos/$REPO/contents/plugins/unskip-ae/skills/unskip-ae/CHANGELOG.md" -H "Accept: application/vnd.github.raw" 2>/dev/null | ver)
if [ -z "$REMOTE" ]; then echo "update-check: skipped (offline or no access to $REPO); local $LOCAL"; exit 0; fi
if [ "$LOCAL" = "$REMOTE" ]; then echo "update-check: up to date ($LOCAL)"; exit 0; fi
NEWEST=$(printf '%s\n%s\n' "$LOCAL" "$REMOTE" | sort -V | tail -1)
if [ "$NEWEST" = "$REMOTE" ]; then echo "update-check: behind (local $LOCAL, latest $REMOTE)"; exit 10; fi
echo "update-check: local $LOCAL is newer than the latest release $REMOTE (unreleased changes)"; exit 0
