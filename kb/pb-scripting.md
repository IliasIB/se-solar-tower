# Programmable block (ingame) scripts

PB scripts are C# that players paste into, or pick for, a Programmable Block. They are a "ship computer", **not
mods**: a separate, smaller API (`Sandbox.ModAPI.Ingame`, `VRage.Game.ModAPI.Ingame`), installed per block, and
published as their own Workshop item type. Main source: the wiki's [Scripting](https://spaceengineers.wiki.gg/wiki/Scripting)
section (much of it adapted from Malware's MDK wiki).

## Anatomy

([wiki: Anatomy of a Script](https://spaceengineers.wiki.gg/wiki/Scripting/The_Anatomy_of_a_Script))

- `public Program()`: constructor, once per compile (world load, paste, recompile). Set
  `Runtime.UpdateFrequency` here to self-run (`Update1`, `Update10`, `Update100`, `Once`) instead of using timer blocks.
- `public void Save()`: optional; write state to the `Storage` string.
- `public void Main(string argument, UpdateType updateSource)`: entry point for every run. `updateSource` is a
  bit field.
- Base class `MyGridProgram` gives `GridTerminalSystem` (find blocks), `Me` (this PB), `Echo` (detail panel),
  `Storage` (persisted string), `Runtime` (timing and limits), `IGC` (antenna messaging).
- MDK2 projects wrap the code in `namespace IngameScript { partial class Program : MyGridProgram { … } }`;
  the PB strips namespaces when packing, so two types with the same name in different namespaces clash.

## Limits and performance

([wiki: The Runtime](https://spaceengineers.wiki.gg/wiki/Scripting/The_Runtime),
[Do's and Don'ts](https://spaceengineers.wiki.gg/wiki/Scripting/Do's_and_Don'ts))

- An **instruction limit** of 50,000 entered code blocks per run (`Runtime.MaxInstructionCount`; every entered
  scope or branch counts; "Script too complex" when hit) stops infinite loops. Being near it means the script does too much: split work over ticks or use coroutines
  ([wiki](https://spaceengineers.wiki.gg/wiki/Scripting/Coroutines_-_Run_operations_over_multiple_ticks)).
- The limit says nothing about speed. The whole game has 16.67 ms per tick; one script at 1 ms in ten PBs costs
  10 ms on the server. Measure with `Runtime.LastRunTimeMs`.
- A script has a size limit, which is what MDK2's minifier is for (`minify=` in `mdk.ini`). The exact character
  limit is not on the wiki pages read: not verified.
- Do: reuse lists and objects, cache blocks and refresh them rarely (`Update100` or slower).
- Don't: fetch blocks every run, use static fields (memory leaks), allocate in frequently run code, or use terminal
  properties/actions when the interface has a direct member.
- Use game time (`Runtime.TimeSinceLastRun`), not wall-clock time: sim speed and pause change it.

## Whitelist

PB scripts have their own, stricter whitelist
([wiki: Whitelist Overview](https://spaceengineers.wiki.gg/wiki/Scripting/Whitelist_Overview)). The MDK2 PB
analyzer (`Mal.Mdk2.PbAnalyzers`) checks it while you type and on build.

## Building with MDK2

([MDK2 docs](https://malforge.github.io/spaceengineers/mdk2/), [wiki: MDK](https://spaceengineers.wiki.gg/wiki/Scripting/MDK))

- Create: `python3 tools/new_project.py add pbscript <Name>` (wraps `dotnet new mdk2pbscript` and writes the Linux
  paths). Write code in `Program.cs` and more `.cs` files; text in `Instructions.readme` is put at the top of the
  script.
- `dotnet build` merges everything into one script file (see [mod-structure.md](mod-structure.md#the-frameworks-project-layout)) with `thumb.png` in
  `<data>/IngameScripts/local/<Name>/` ([environment.md](environment.md#paths)). In game: Programmable Block →
  Edit → Browse Scripts.
- `mdk.ini`: `minify=none|trim|stripcomments|lite|full`, `namespaces=` (allowed namespaces, for mixins),
  `ignores=`, `macros=`. `mdk.local.ini`: `output`, `binarypath`, `interactive=DoNothing` (no Hub).
- **Mixin projects** (shared projects) share code between scripts and mods; **unit-test projects** test scripts
  outside the game (MDK2 templates `mdk2pbmixin`, script unit test). Not set up in this framework yet.

## Useful references

- Blocks and groups: [Grid Terminal System](https://spaceengineers.wiki.gg/wiki/Scripting/The_Grid_Terminal_System),
  [Block Groups](https://spaceengineers.wiki.gg/wiki/Scripting/Block_Groups)
- Displays: [Text Panels and Drawing Sprites](https://spaceengineers.wiki.gg/wiki/Scripting/Text_Panels_and_Drawing_Sprites)
- Config in Custom Data: [Handling Configuration and Storage](https://spaceengineers.wiki.gg/wiki/Scripting/Handling_Configuration_and_Storage) (`MyIni`)
- Inter-grid messages: [Antenna Communication (IGC)](https://spaceengineers.wiki.gg/wiki/Scripting/Antenna_Communication_(IGC))
- Maths: [Vector Transformations](https://spaceengineers.wiki.gg/wiki/Scripting/Vector_Transformations_with_World_Matrices),
  [PID Controllers](https://spaceengineers.wiki.gg/wiki/Scripting/PID_Controllers)
- Debugging: [Debugging Your Scripts](https://spaceengineers.wiki.gg/wiki/Scripting/Debugging_Your_Scripts);
  the Programmable Block DebugAPI mod draws in 3D and measures time ([PB tools](https://spaceengineers.wiki.gg/wiki/Scripting/Tools))
