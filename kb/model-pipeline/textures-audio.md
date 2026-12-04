# Textures and audio without SEUT

Both single-file tools run under Wine 11.22 in a fresh prefix, no extra runtimes needed (verified here: a 256×256
RGBA PNG became a DDS with DXGI format 99 = `BC7_UNORM_SRGB` and 9 mips; a 1 s 16-bit mono WAV became a
`RIFF`/`XWMA` file with format tag `0x161`). Each call takes about 5 s, mostly Wine start-up. A BC7 block icon
made this way shows in the G menu, and a 3 s 44.1 kHz mono tone encoded this way (48 kbit/s, xWMAEncode's
default) plays cleanly from a Sound Block as a `D3` sound (both verified here).

```sh
export WINEPREFIX=~/.local/share/se-modding/wine WINEDEBUG=-all
T="$(python3 tools/se_paths.py --get game_tools)"
wine "$T/TexturePacking/Tools/texconv.exe" -nogpu -ft DDS -f BC7_UNORM_SRGB -sepalpha -sRGB -y -o out in_cm.png
wine "$T/xWMAEncode.exe" in.wav out/in.xwm
```

texconv prints `WARNING: using BC6H / BC7 CPU codec` with `-nogpu`; that is expected. It names the output
`<input>.DDS` (or `.PNG`) with an **upper-case extension** (verified here); rename it to the `.dds` the
definitions use. The game's texconv build has no `-l` (lower-case) option: its help does not list one, and
passing it prints the usage text and converts nothing (verified here). Decoding works too: `-ft PNG` turns a
game `.dds` (BC7 included) into a PNG that Blender can read (verified here).

Native Linux alternatives, also not verified for SE: AMD Compressonator's CLI (BC7 encoding) for textures, and
plain `.wav` (no conversion needed) for sounds ([assets.md](../assets.md#sounds)).
