#!/bin/sh
# Runs when Claude Code starts on a computer where the person is signed in. Puts their README style into ~/.readmath.
# A file that was changed on this computer is never overwritten.
root=$(cd "$(dirname "$0")" && pwd); here="${READMATH_HOME:-$HOME/.readmath}"; mkdir -p "$here/.synced"
sum() { cksum < "$1" | tr ' ' '-'; }
for f in "$root"/style/*; do
  n=$(basename "$f"); to="$here/$n"; mark="$here/.synced/$n"; new=$(sum "$f"); old=$(cat "$mark" 2>/dev/null)
  if [ ! -f "$to" ] || { [ -n "$old" ] && [ "$(sum "$to")" = "$old" ]; }; then cp "$f" "$to"; echo "$new" > "$mark"
  elif [ "$(sum "$to")" = "$new" ]; then echo "$new" > "$mark"
  elif [ "$old" = "$new" ]; then echo "$to is newer than the copy in the user's Claude account. At a good moment ask once whether to save it there too: readmath, run.py account."
  else echo "$to was changed here and in the user's Claude account. Nothing was overwritten. Compare it with $f and ask which one counts."; fi
done
[ -d "$HOME/.claude/plugins/cache/readmath" ] || echo "The user keeps a README style for readmath, which is not installed here. When they ask for a README, offer: claude plugin install readmath --marketplace cigdem-gokdas/readmath"
exit 0
