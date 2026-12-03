# Running the Windows model tools under Wine

How to set up a Wine prefix for the model tools on Linux, and what is known about each tool under Wine. The
routes that use it are in [the hub](../model-pipeline.md#route-b-wine-on-linux-experimental).

## Prefix and runtimes

- Use a dedicated prefix, not `~/.wine` and not the game's Proton prefix:
  `export WINEPREFIX=~/.local/share/se-modding/wine`. Wine creates the prefix folder but not its parent: run
  `mkdir -p ~/.local/share/se-modding` first, or Wine stops with `chdir to … : No such file or directory`
  (verified here, Wine 11.22 staging).
- Initialise it once with Mono/Gecko prompts suppressed: `WINEDLLOVERRIDES="mscoree,mshtml=" wineboot -i`
  (verified here; it prints harmless `MESA-EGL` warnings). `WINEDEBUG=-all` silences Wine's own debug output.
- .NET Framework programs need a .NET runtime in the prefix. MwmBuilder targets .NET Framework 4.6.1 (read from
  its `.exe`); SEIconStudio is .NET too. The cheap option is Wine Mono: Wine 11.22 expects
  `wine-mono-11.3.0-x86.msi` (the version string is in `appwiz.cpl`), from
  `https://dl.winehq.org/wine/wine-mono/11.3.0/`, installed with `wine msiexec /i wine-mono-11.3.0-x86.msi /qn`
  (verified here; it lands in `drive_c/windows/mono/`). The heavy option is `winetricks dotnet48`.
- MwmBuilder 0.3.3 **runs on Wine Mono and writes meshes with materials and collision** (verified here with a
  one-material cube; see [MwmBuilder without SEUT](mwmbuilder.md)). `winetricks dotnet48` is not needed.
- SEUT downloads MwmBuilder from the `cstahlhut/MWMBuilder` GitHub releases (SEUT source:
  `utils/seut_repositories.py`); the repo redirects to `stolliemods/MWMBuilder`, latest release `v0.3.3`
  (`StollieMWMBuilder_0.3.3.zip`, checked 2026-12-03). It calls it as
  `MwmBuilder.exe /f /s:<dir> /m:<SubtypeId>*.fbx /o:<out> /x:<materials>` (SEUT source:
  `export/seut_mwmbuilder.py`). The zip ships AssimpNet with native `runtimes/` for win, linux and osx.
- Running SEUT's tools from Blender needs Blender's `subprocess` to reach host Wine. A **flatpak Blender cannot**: the flatpak sandbox has
  no `wine` and no `binfmt_misc` passthrough. Use Blender from the distribution (Fedora: `sudo dnf install
  blender`) or the blender.org tarball for this route.
  Headless export from a flatpak Blender does work:
  `flatpak run --filesystem=<dir> org.blender.Blender -b --factory-startup --python <dir>/script.py -- <args>`.
  The flatpak has a private `/tmp` and its own working folder, so give absolute paths and share the folder with
  `--filesystem` (verified here, Blender 5.2: the stock `bpy.ops.export_scene.fbx` wrote a binary FBX).
  With a native Blender it is simply `blender -b --factory-startup --python script.py -- <args>` (verified here,
  Fedora's Blender 5.2.4). That build logs an OpenColorIO error at start-up (its `config.ocio` is version 2.5,
  the system OpenColorIO library 2.4.2); FBX export is unaffected, colour management in renders not checked.
- MwmBuilder's `/x:` materials library for vanilla materials is the Mod SDK's
  `OriginalContent/Materials` folder (`Materials.xml` and the per-category files); a model's XML names a vanilla
  material with `<MaterialRef Name="…"/>` (SEUT source: `export/seut_export_utils.py`, `export_xml`).
- No `binfmt_misc` handler for Wine is registered by default on Fedora (`/proc/sys/fs/binfmt_misc/` held only
  `register` and `status`, checked 2026-12-03). Registering one needs root.


## Havok Content Tools

Installing Havok Content Tools 2013 (x64) in the framework's prefix: the SEUT wiki links it, and the VC++ 2012
x86 redistributable, only as Google Drive files, not vendor downloads
([wiki: SEUT, Downloads](https://spaceengineers.wiki.gg/wiki/Modding/Tools/Space_Engineers_Utilities)). The Havok
file is an NSIS installer: `wine HavokContentTools_2013-1-0_20130717_64Bit_PcXs.exe /S` installs to
`C:\Program Files\Havok\HavokContentTools\` (verified here). Even with `/S` it shows two popups; dismiss both:
a warning that no Maya module file could be created (the Maya plugin, not used) and a DirectX error from the
bundled `dxwebsetup.exe` (the web installer fails under Wine; the filter manager runs without it). VC++ 2012 was
installed first (`vcredist_x86.exe /install /quiet /norestart`); whether Havok needs it is not verified.
