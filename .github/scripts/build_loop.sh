#!/usr/bin/env bash
# Intentionally refuse an old release command rather than run an AI repair loop.
echo "Retired: use build_reviewed.sh with a clean checkout of the pinned upstream commit." >&2
exit 1
