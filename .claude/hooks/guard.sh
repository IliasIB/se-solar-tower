#!/bin/sh
# Blocks commands that destroy game data, edit the game install, publish mods, or force git past its safety checks.
# A seatbelt, not a sandbox: it only sees the command line, and it is trivially bypassable by an agent that wants to.
# The rules it enforces live in CLAUDE.md rules 1-3: publishing and irreversible actions are the user's to run, and
# the game install is read-only.
#
# Test:
#   printf '%s' '{"tool_input":{"command":"git push --force"}}' | sh .claude/hooks/guard.sh; echo $?
# exit 2 = blocked (stderr goes back to the agent), exit 0 = allowed.

input=$(cat)

block() {
  echo "Blocked by .claude/hooks/guard.sh: $1" >&2
  echo "Leave this to the user: show the exact command and let them run it ('! <command>' in the prompt)." >&2
  exit 2
}

# Only match a command at the start of the line or after a separator, so that a commit message or a grep that merely
# mentions 'git reset --hard' does not trip the hook.
start='("command" *: *"|&&|;|\||\\n|\$\(|`) *(sudo +)?'

# The game's data folder (saves, blueprints, local mods, mod storage, logs) lives in the Proton prefix; the install
# is read-only reference. Matched by the path fragments every spelling of those locations contains.
data='(compatdata/244850|AppData/Roaming/SpaceEngineers|SE_DATA_DIR)'
install='(steamapps/common/SpaceEngineers|SE_GAME_DIR)'
destroy='(rm|rmdir|shred|unlink|find +[^|;&`]*(-delete|-exec +rm))'
# find puts the path before -delete, so for find check the path first and the action after it too.
finddel='find +[^|;&`]*%s[^|;&`]*(-delete|-exec +rm)'

# One exception (CLAUDE.md rule 2): throwaway local test mods the agent made, named ZZTest* (kb/testing.md), may be
# removed, but only by a command that is nothing but `rm -r[f]` of such folders: every argument ends in
# /Mods/ZZTest<name>, no globs, no `..`, nothing chained.
q='(\\")?'
zz="[^ \"\\\\|;&\`*?]*/Mods/ZZTest[A-Za-z0-9_-]+/?"
if printf '%s' "$input" | grep -Eq "\"command\" *: *\"rm +(-[rRf]+ +)+(${q}${zz}${q} +)*${q}${zz}${q}\" *[,}]" \
  && ! printf '%s' "$input" | grep -q '\.\./'; then
  exit 0
fi

for target in "$data" "$install"; do
  if printf '%s' "$input" | grep -Eq "${start}${destroy}[^|;&\`]*${target}" \
    || printf '%s' "$input" | grep -Eq "${start}$(printf "$finddel" "$target")"; then
    [ "$target" = "$data" ] && block "deleting from the game's data folder (saves, Mods/, Storage/, modinfo.sbmi)"
    block "deleting from the game install"
  fi
done
printf '%s' "$input" | grep -Eq "${start}(rm|unlink|shred)[^|;&\`]*modinfo\\.sbmi" \
  && block "deleting modinfo.sbmi (without it the next publish creates a new Workshop item)"
# Copy-like commands write to their last argument; reading from the install (cp <install>/x mod/) is fine.
printf '%s' "$input" | grep -Eq "${start}(cp|mv|install|rsync|ln)[^|;&\`]* [^ |;&\`]*${install}[^ |;&\`]*(\\\\\"|'|\") *([,}]|&&|;|\|)" \
  && block "writing into the game install (copy the file into the mod instead; CLAUDE.md rule 3)"
printf '%s' "$input" | grep -Eq "${start}(cp|mv|install|rsync|ln)[^|;&\`]* [^ |;&\`]*${install}[^ |;&\`]* *(&&|;|\|)" \
  && block "writing into the game install (copy the file into the mod instead; CLAUDE.md rule 3)"
printf '%s' "$input" | grep -Eq "${start}(tee|sed +-i|truncate)[^|;&\`]*${install}" \
  && block "writing into the game install (copy the file into the mod instead; CLAUDE.md rule 3)"
printf '%s' "$input" | grep -Eq ">>? *[\"']?[^ ]*${install}" \
  && block "redirecting output into the game install"

# Publishing is outward-facing; only the user publishes, from the game.
printf '%s' "$input" | grep -Eiq "${start}(wine +)?[^ |;&\`]*SEWorkshopTool[^ |;&\`]*( |\"|$)" \
  && block "publishing to the Workshop"

pre="${start}git +(-C +[^ ]+ +)?"
printf '%s' "$input" | grep -Eq "${pre}add +[^|;&\`]*(-f\\b|--force)" && block "git add --force (ignored files are ignored for a reason)"
printf '%s' "$input" | grep -Eq "${pre}push +[^|;&\`]*(--force|-f\\b|\\+[a-zA-Z])" && block "git push --force"
printf '%s' "$input" | grep -Eq "${pre}reset +[^|;&\`]*--hard" && block "git reset --hard (throws away uncommitted work)"
printf '%s' "$input" | grep -Eq "${pre}clean +[^|;&\`]*(-[a-zA-Z]*f|--force)" && block "git clean -f (deletes untracked files)"

exit 0
