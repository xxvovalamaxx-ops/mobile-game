#!/bin/bash
# fresh.sh SECONDS GODOT args...   Runs Godot under that time limit, and imports first if that is needed: one turn in the queue instead of two, and none for an import that would do nothing.
# Needed means: a file came or went, the content of something Godot imports changed, or a script's class_name or extends line did.
# It compares contents, not dates, so it can also judge a .godot folder that setup.sh copied from another place. FORCE=1 imports anyway.
no=(':!docs' ':!*.md' ':!*.py' ':!*.sh' ':!*.yml' ':!tests/shots'); code=(':!*.gd' ':!*.gdshader' ':!*.gdshaderinc' ':!*.tscn' ':!*.tres')   # Godot reads these as they are
key(){   # names as they are, umlauts and spaces too; which files are gone is asked of git, not of the shell
  local ls="git -c core.quotePath=false ls-files"; local -x LC_ALL=C
  $ls -d | sort -u > "$tmp.gone"
  { $ls -c -o --exclude-standard -- . "${no[@]}" | sort -u | comm -23 - "$tmp.gone"
    { $ls -s -- . "${no[@]}" "${code[@]}" | sed -E 's/^[0-9]+ ([0-9a-f]+) [0-9]\t/\1 /'
      $ls -m -o --exclude-standard -- . "${no[@]}" "${code[@]}" | sort -u | comm -23 - "$tmp.gone" > "$tmp"
      git hash-object --stdin-paths < "$tmp" > "$tmp.sum" || echo "unreadable $(date +%s%N)"   # a file git cannot read: never the same key twice, so import
      paste -d' ' "$tmp.sum" "$tmp"
    } | awk 'FILENAME != "-" { gone[$0]; next } { h = $1; sub(/^[^ ]+ /, ""); k[$0] = h } END { for (f in k) if (!(f in gone)) print k[f], f }' "$tmp.gone" - | sort
    git grep --untracked -hE '^(class_name|extends|@tool)' -- '*.gd' | sort
  } | sha1sum; }
T=$1; shift; tmp=$(mktemp); trap 'rm -f "$tmp" "$tmp.gone" "$tmp.sum"' EXIT
if [ "${FORCE:-0}" = 1 ] || [ "$(key)" != "$(cat .godot/import_key 2>/dev/null)" ]; then
  rm -f .godot/import_key; s=$(date +%s); log=$(timeout 240 "$1" --path . --headless --import 2>&1 </dev/null); r=$?
  bad=$(grep -cE "SCRIPT ERROR|Parse Error|^ERROR" <<< "$log"); echo "fresh.sh: imported in $(( $(date +%s) - s )) s, exit $r, $bad errors"
  # Only a clean import is remembered: after errors the next run imports again, as it always did.
  if [ $r = 0 ] && [ "$bad" = 0 ]; then key > .godot/import_key; else grep -E "SCRIPT ERROR|Parse Error|^ERROR" <<< "$log" | head -12; fi
fi
timeout "$T" "$@" </dev/null; r=$?; [ $r = 124 ] && echo "fresh.sh: timed out after $T s"; exit $r
