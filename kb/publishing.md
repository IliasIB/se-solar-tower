# Publishing

Publishing is **the user's action**, done from inside the game. The agent prepares the mod and the checklist
([procedures.md](procedures.md#publish-or-update)). Source unless noted:
[wiki: Creating and Uploading Mods](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Creating_And_Uploading_Mods).

## Platforms

Two platforms: **Steam Workshop** and **mod.io** (consoles and non-Steam PC). The publish dialog lets you choose
either or both. Script mods (`.cs`) do not run on consoles
([wiki: Modifying Mods by Other Creators](https://spaceengineers.wiki.gg/wiki/Modding/Tutorials/Modifying_Mods_by_Other_Creators)),
and some mods are not available on mod.io ([wiki: Features](https://spaceengineers.wiki.gg/wiki/Features#Platform_Differences)).

## Thumbnail

`thumb.png` or `thumb.jpg` in the mod root (in an MDK2 project: `thumb.png` next to the `.csproj`).

| Platform | Required | Limits |
|---|---|---|
| Steam | no | **under 1 MB** if present |
| mod.io | **yes** | at least 512×288, under 8 MB |

`tools/check_mod.py` checks both. A thumbnail can be changed later without republishing: Steam via SEWorkshopTool
(Windows), mod.io in the site's Admin page.

## Publish

1. Test the mod locally ([testing.md](testing.md)).
2. In game: Load Game → any world → Edit Settings → Mods → select the local mod → **Publish**. Pick tags and
   platforms → OK.
3. The game writes **`modinfo.sbmi`** into the mod folder with the Workshop/mod.io IDs. In the framework: copy it
   into the project's `Content/` and commit it, so the next build keeps deploying it and the link survives a
   reinstall. MDK2's `donotclean` keeps the copy in the output folder in the meantime.
4. On the Workshop page: description, screenshots, a link to the mod.io version if any, and **subscribe to the
   Discussions forum** or you will not be notified of posts.

Visibility: *Public*; *Friends-only* (dedicated servers have no friends); *Hidden* (only you and moderators; others
fail to download); *Unlisted* (works on servers, not listed). Only you see the yellow non-public banner.

## Update

Same as publishing. With `modinfo.sbmi` present, the dialog asks to update the existing item. Without it, the game
publishes a **new** item. Write change notes on the Workshop page (Change Notes tab) or on mod.io (Admin → Files).

If `modinfo.sbmi` is lost, recreate it:

```xml
<?xml version="1.0"?>
<MyObjectBuilder_ModInfo xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <WorkshopIds>
    <WorkshopId>
      <Id>1234567890</Id>
      <ServiceName>Steam</ServiceName>
    </WorkshopId>
    <WorkshopId>
      <Id>1234567890</Id>
      <ServiceName>mod.io</ServiceName>
    </WorkshopId>
  </WorkshopIds>
</MyObjectBuilder_ModInfo>
```

Keep one `<WorkshopId>` per platform the mod is on. The Steam ID is the `id=` in the Workshop URL; the mod.io ID is
on the mod's page.

A separate test item per git branch is possible with MDK2's `[mdk-branch:<branch>]` sections
([mod-structure.md](mod-structure.md#the-frameworks-project-layout)).

## Policy

([wiki: Official Mod Policy](https://spaceengineers.wiki.gg/wiki/Modding/Official_Mod_Policy); Keen's
[Community Code of Conduct](https://www.spaceengineersgame.com/communities/community-code-of-conduct/),
[mod.io posting guidelines](https://mod.io/g/spaceengineers/r/modio-posting-guidelines),
[EULA](https://www.spaceengineersgame.com/eula/))

Moderators delete: copies of someone else's mod or blueprint without permission; content violating the code of
conduct or the Steam/mod.io agreements; and content containing **plugins, `.dll`, `.exe` or other suspect
material**.

### DLC content

From the Mod SDK's `OriginalContent/Models/Readme.txt`, quoted on the policy page:

- Content that **uses DLC assets**, original or derived (models, textures), must be flagged as requiring that DLC,
  and each definition using them needs `<DLC>Name</DLC>` (several allowed), e.g. `<DLC>SparksOfTheFuture</DLC>`.
- Re-creating DLC **functionality** with your own assets needs no flag: Keen does not lock functionality behind DLC.
- When unsure, flag it. Incorrectly flagged content is removed without warning; repeat offences can lead to a ban.
