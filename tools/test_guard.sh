#!/bin/sh
# Feeds sample commands to .claude/hooks/guard.sh and checks each is blocked (exit 2) or allowed (exit 0).
# Run after changing the hook: sh tools/test_guard.sh   (CI runs it too). Exit 0 = all cases behave.

cd "$(dirname "$0")/.." || exit 1
fail=0

# The hook exits 2 on purpose: capture the status with `|| rc=$?` so callers under `set -e` keep going.
verdict() {
  rc=0
  printf '{"tool_input":{"command":"%s"}}' "$2" | sh .claude/hooks/guard.sh >/dev/null 2>&1 || rc=$?
  [ "$rc" -eq "$1" ] || { echo "expected exit $1, got $rc: $2"; fail=1; }
}
block() { verdict 2 "$1"; }
allow() { verdict 0 "$1"; }

# The commands are text fed to the hook, as an agent would type them: the tilde must stay literal.
# shellcheck disable=SC2088
P='~/.local/share/Steam/steamapps'
PFX="$P/compatdata/244850/pfx/drive_c/users/steamuser/AppData/Roaming/SpaceEngineers"

block "rm -rf $PFX/Saves"
block 'rm -r \"$SE_DATA_DIR/Mods/Foo\"'
block "cd x && rm -rf $PFX/Storage"
block "find $P/compatdata/244850 -name x -delete"
block 'rm MyMod/Content/modinfo.sbmi'
block "cp x.sbc $P/common/SpaceEngineers/Content/Data/"
block "sed -i s/a/b/ $P/common/SpaceEngineers/Content/Data/Ammos.sbc"
block "echo hi > $P/common/SpaceEngineers/Content/x"
block 'wine SEWorkshopTool.exe --upload'
block 'git push --force origin main'
block 'git reset --hard HEAD~1'
block 'git clean -fd'
block 'git add -f tools/.cache'

# Throwaway test mods named ZZTest* may go, alone and by name only.
allow "rm -r $PFX/Mods/ZZTestLShape"
allow "rm -rf $PFX/Mods/ZZTestLShape/ $PFX/Mods/ZZTestCube"
allow 'rm -r \"$SE_DATA_DIR/Mods/ZZTestFoo\"'
block "rm -r $PFX/Mods/ZZTest*"
block "rm -r $PFX/Mods/ZZTestA $PFX/Saves"
block "rm -r $PFX/Mods/ZZTestA/../TheFactoryMustGrow"
block "rm -r $PFX/Mods/ZZTestA && rm -r $PFX/Saves"
block "rm -r $PFX/Mods/MyRealMod"
block "rm -r $PFX/Mods/ZZTestA/Data/../../Foo"

allow "ls $PFX"
allow "cat $P/common/SpaceEngineers/Content/Data/Ammos.sbc"
allow "cp $P/common/SpaceEngineers/Content/Data/Ammos.sbc MyMod/Content/Data/"
allow 'python3 tools/sbc_find.py --subtype X'
allow 'dotnet build MyMod'
allow 'rm -rf MyMod/bin MyMod/obj'
allow 'git commit -m \"do not git reset --hard\"'
allow 'grep -rn modinfo.sbmi kb/'
allow 'grep -rn SEWorkshopTool kb/'
allow 'git push origin main'

[ "$fail" -eq 0 ] && echo "test_guard: all cases behave"
exit $fail
