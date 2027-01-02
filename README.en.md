# Brown Dust 2 Asset Index

[Simplified Chinese (default)](README.md) · [English](README.en.md)

![Brown Dust 2](header/header.png)

This repository organizes character illustrations, skill cutscenes, dating interactions, GluLink, and related UI and audio assets from **Brown Dust 2**. It provides a shared asset library and indexes for BD2ModManager, BD2ModPreview, and BD2GluRing.

> The folders have been reorganized for browsing and compatibility; they do not reflect the original storage layout of the official game. This is an unofficial project. Rights to the game assets belong to their respective owners. Asset indexes describe resource mappings, not account ownership or unlock status.

## Quick index

| Object | Recommended entry point | Main asset directories |
| --- | --- | --- |
| Characters and costumes | [characters.json](characters.json), [index.json](index.json) | [Standing illustrations](spine-4.2/char/), [costume previews](ui/illust/illust_inven_char/), [portraits](ui/icon/icon_char/) |
| Skill cutscenes | [modpreview.json](modpreview.json), [skill audio index](audio/cutscene/index.json) | [Skill animations](spine-4.2/cutscenes/), [visual timelines](spine/cutscenes/timelines/), [audio](audio/cutscene/) |
| Dating interactions | [modmanager.json](modmanager.json), [modpreview.json](modpreview.json), [dating audio index](audio/dating/index.json) | [Dating animations and configuration](spine-4.2/illust/illust_dating/), [interaction configuration and audio](audio/dating/) |
| GluLink | [glulink/index.json](glulink/index.json), [GluLink audio index](audio/glulink/index.json) | [Story configuration](glulink/), [video calls](spine-4.2/videocall/), [UI](ui/glulink/) |
| Lobby wallpapers | [index.json](index.json), [modpreview.json](modpreview.json); see the new classification below | [Special illustrations](ui/spec_illust/), [lobby wallpapers](ui/bg/bg_home_wallpaper/), [thumbnails](ui/thumb/thumb_specialIllust/) |
| Backgrounds and other assets | [modpreview.json](modpreview.json) | [Story backgrounds](ui/novel_background/), [skill backgrounds](backgrounds/cutscene/), [UI](ui/), [NPCs](spine-4.2/npc/) |

> Paths are relative to the repository root. The links in this table point to directories present on the default branch. Different objects may reference the same image, skeleton, or audio file; do not duplicate shared assets merely to group them.

## 1. Characters and illustrations

Start with [characters.json](characters.json) to find the character and costume IDs. Use [index.json](index.json) to resolve current costumes, legacy aliases, dating scenes, backgrounds, and audio.

| Asset type | Location |
| --- | --- |
| Spine 4.2 animated standing illustrations (`.skel`, `.atlas`, textures) | [spine-4.2/char/](spine-4.2/char/), usually in `char<costume ID>` |
| Legacy Spine animations | [spine/char/](spine/char/) (compatibility path) |
| Standard illustrations and costume previews | [ui/illust/illust_char/](ui/illust/illust_char/), [illust_inven_char/](ui/illust/illust_inven_char/), [illust_simple_char/](ui/illust/illust_simple_char/) |
| Loop illustrations and portraits | [illust_loop_char/](ui/illust/illust_loop_char/), [ui/icon/icon_char/](ui/icon/icon_char/), [ui/icon/icon_costume/](ui/icon/icon_costume/) |
| Expressions and facial assets | [ui/illust/illust_face/](ui/illust/illust_face/) |
| Illustration backgrounds | `illustrationBackgrounds` in [modpreview.json](modpreview.json); images in [ui/novel_background/](ui/novel_background/) and [ui/bg/novel_background/](ui/bg/novel_background/) |
| Character voice lines | [audio/char/index.json](audio/char/index.json), Japanese [ja-JP/](audio/char/ja-JP/), Korean [ko-KR/](audio/char/ko-KR/) |

Costume IDs are typically six-digit zero-padded strings, such as `003393`. Character and costume IDs are not interchangeable. Use the actual `standing_skeleton`, `character_image`, and other indexed fields instead of guessing filenames from character names.

## 2. Skill cutscenes

| Asset type | Location |
| --- | --- |
| Skill preview images and icons | [ui/illust/illust_skill_char/](ui/illust/illust_skill_char/), [ui/icon/icon_skill/](ui/icon/icon_skill/), [ui/icon/skillicon/](ui/icon/skillicon/) |
| Spine 4.2 skill animations | [spine-4.2/cutscenes/](spine-4.2/cutscenes/), `cutscene_char<costume ID>/` (skeletons, atlases, textures, and some `bg/` folders) |
| Legacy skill animations | [spine/cutscenes/](spine/cutscenes/) (compatibility path) |
| Visual timelines and revisions | [spine/cutscenes/timelines/](spine/cutscenes/timelines/), selected by `cutsceneRevisions` in [modpreview.json](modpreview.json) |
| Skill backgrounds and animated layers | [backgrounds/cutscene/](backgrounds/cutscene/) and `bg/` inside individual skill folders |
| Skill audio index | [audio/cutscene/index.json](audio/cutscene/index.json) |
| Skill voices and sound effects | [ja-JP/](audio/cutscene/ja-JP/), [ko-KR/](audio/cutscene/ko-KR/), [sfx/](audio/cutscene/sfx/) |
| Audio timelines | [audio/cutscene/timelines/](audio/cutscene/timelines/), [source/](audio/cutscene/timelines/source/), [spine-4.2/](audio/cutscene/timelines/spine-4.2/) |

Visual and audio timelines are matched by `visualSignature`. A matching character or filename alone does not establish compatibility.

## 3. Dating interactions

Dating interactions are indexed by scene resource IDs (such as `illust_dating1`) and native lobby item IDs. Neither is the same as an individual interaction point ID.

| Asset type | Location |
| --- | --- |
| Characters and dating scene mapping | `dating` in [characters.json](characters.json), `datingIds` in [index.json](index.json) |
| Native Manager scene mapping | `dating` in [modmanager.json](modmanager.json) |
| Preview skeleton and scene resource mapping | `datingAssets` in [modpreview.json](modpreview.json) |
| Animated dating skeletons, textures, and exported prefab configuration | [spine-4.2/illust/illust_dating/](spine-4.2/illust/illust_dating/), containing scene folders and `illust_dating*.prefab.json` |
| Legacy dating animations | [spine/illust/illust_dating/](spine/illust/illust_dating/) (compatibility path) |
| Interactions and audio mapping | `illust_dating*.json` in [audio/dating/](audio/dating/) and its [index.json](audio/dating/index.json) |
| Interaction voices | Indexed OGG files in [audio/dating/](audio/dating/); do not guess the scene of unmapped files from their hashes |
| Dating wallpapers and thumbnails | [ui/spec_illust/](ui/spec_illust/), [ui/thumb/thumb_specialIllust/](ui/thumb/thumb_specialIllust/); follow the actual wallpaper ID or index mapping |

Skeleton names may have variant suffixes, such as `illust_dating22_1` and `illust_dating22_2`. Follow the configuration references rather than constructing paths from scene numbers.

## 4. GluLink

GluLink is a distinct branching-story, phone-call, and video-call asset system. Rather than storing every media file in `glulink/`, its story configuration references files throughout the shared library.

| Asset type | Location |
| --- | --- |
| Profile index and file entry points | [glulink/index.json](glulink/index.json) |
| Profile directories | [glulink/profiles/](glulink/profiles/), one `<profileId>/` per character, such as [profiles/1/](glulink/profiles/1/) |
| Branch routes, dialogue, choices, and media references | Each profile's `route.json` |
| Story catalog and statistics | Each profile's `catalog.json` |
| Localized text | Each profile's `text/` (Simplified Chinese, Traditional Chinese, English, Japanese, Korean) |
| VN visual performance and animation curves | Each profile's `timeline-visual.json` and `animation-curves.json` |
| Profile voice mapping | Each profile's `audio.json`; global [audio/glulink/index.json](audio/glulink/index.json) |
| Japanese and Korean GluLink voices | [audio/glulink/ja-JP/](audio/glulink/ja-JP/), [audio/glulink/ko-KR/](audio/glulink/ko-KR/), grouped by profile ID |
| Spine video call skeletons, atlases, and textures | [spine-4.2/videocall/](spine-4.2/videocall/) |
| VN animated character illustrations | [spine-4.2/char/](spine-4.2/char/), [spine-4.2/npc/](spine-4.2/npc/), resolved from the route's Spine references |
| UI, facial expressions, and story backgrounds | [ui/glulink/](ui/glulink/), [ui/illust/illust_face/](ui/illust/illust_face/), [ui/novel_background/](ui/novel_background/) |
| GluLink wallpapers | [ui/spec_illust/](ui/spec_illust/), matched by the route's `specialMedia` references |

The story configuration under `glulink/` does not represent all official assets or account entitlements. Voice coverage follows the language and inclusion rules declared in `audio.json`. When a profile is added, update the profile index rather than hardcoding character or costume IDs.

## 5. Lobby wallpapers

Lobby wallpapers have their own resource categories, distinguishing main images, thumbnails, animated resources, and localized variants. A single image may be referenced by dating or GluLink.

### Existing asset paths on the default branch

| Asset type | Location |
| --- | --- |
| Standard lobby wallpapers | [ui/bg/bg_home_wallpaper/](ui/bg/bg_home_wallpaper/) |
| Special illustrations, dating and GluLink wallpapers | [ui/spec_illust/](ui/spec_illust/) |
| Special illustration thumbnails | [ui/thumb/thumb_specialIllust/](ui/thumb/thumb_specialIllust/) |
| Story and lobby backgrounds | [ui/novel_background/](ui/novel_background/), [ui/bg/novel_background/](ui/bg/novel_background/) |
| Animated special illustrations and dating wallpapers | [spine-4.2/illust/illust_special/](spine-4.2/illust/illust_special/), [spine-4.2/illust/illust_dating/](spine-4.2/illust/illust_dating/); for skill performances, see section 2 |

### New lobby classification (resource organization branch)

The [lobby resource catalog](https://github.com/LLsetnow/Brown-Dust-2-Asset/tree/feat/lobby-resource-catalog-24210/lobby) is on a dedicated organization branch, not yet merged into the default branch. Its target layout is indexed by official `LobbySettingItemTable.Id` and has five categories:

| Directory | Contents |
| --- | --- |
| `lobby/movie/` | Performance or animated wallpapers |
| `lobby/dating/` | Dating and special illustration wallpapers (official Type 2) |
| `lobby/wallpapers/` | Standard lobby wallpapers |
| `lobby/backgrounds/` | Backgrounds |
| `lobby/illustrations/` | Interaction illustrations (official Type 5 Friendship) |

Category indexes distinguish main assets, thumbnails, animation references, and locale variants. `lobby/gallery-index.json` is the unified entry point; `lobby/legacy-path-map.json` records legacy path migrations. Animated items may lack a static main image; a thumbnail or Spine reference is not a full-resolution main image. The default branch retains existing paths until consumers have migrated and compatibility has been verified.

## 6. Other assets

- NPCs and monsters: [spine-4.2/npc/](spine-4.2/npc/), [ui/illust/illust_npc/](ui/illust/illust_npc/), [ui/illust/illust_boss/](ui/illust/illust_boss/).
- Avatars, maps, and shared UI: [spine/avatar/](spine/avatar/), [ui/map/](ui/map/), [ui/minimap/](ui/minimap/), [ui/atlas/](ui/atlas/), [ui/icon/](ui/icon/).
- Dialogue and special performances: [spine-4.2/illust/illust_talk/](spine-4.2/illust/illust_talk/), [spine-4.2/illust/illust_special/](spine-4.2/illust/illust_special/).
- Minigames: [audio/minigames/](audio/minigames/) and `minigames` in [modpreview.json](modpreview.json).

## 7. Root indexes and versions

| File | Purpose |
| --- | --- |
| [catalog-manifest.json](catalog-manifest.json) | Game version, catalog version, synchronized file paths, and SHA-256 hashes; not an enumeration of all media files. |
| [characters.json](characters.json) | Character names, costumes, standing and skill skeletons, images, and dating IDs. |
| [index.json](index.json) | Keyed by four-digit zero-padded character IDs; maps current costumes, legacy aliases, backgrounds, dating scenes, and audio. |
| [modmanager.json](modmanager.json) | Native dating entries and scene mappings required by Manager. |
| [modpreview.json](modpreview.json) | Illustration backgrounds, dating assets, skill timeline revisions, minigames, and the GluLink entry point. |

Common fields in `index.json`:

| Field | Meaning |
| --- | --- |
| `canonicalCostumeIds` / `costumeIds` | Current canonical costume IDs / IDs including legacy aliases and available variants. |
| `costumeAssetIds` / `spine42CostumeAssetIds` | Asset IDs actually present in the legacy / Spine 4.2 character folders. |
| `costumeIdAliases` | Maps legacy or variant IDs to canonical costume IDs. |
| `datingIds` / `datingLobbyIds` / `datingInteractionIds` | Dating scene resource IDs, native lobby item IDs, and nonzero interaction IDs. |
| `backgroundIds` / `backgroundsByCostume` | Illustration background IDs and mappings grouped by canonical costume. |
| `audioIds` / `audioEventIds` / `audioFiles` | Audio IDs, event names, and relative paths under their character, skill, or dating audio category. |

Use `gameVersion` / `catalogVersion` in [catalog-manifest.json](catalog-manifest.json) as the version reference. Older clients enforce an allowlist for synchronization paths. GluLink is discovered through `glulink.index` in `modpreview.json` and the separate audio index; do not add entire new media directories to the legacy manifest.

## 8. Maintenance guides

- [Runtime asset catalog specification](docs/runtime-catalogs.md)
- [Game update and asset synchronization guide](docs/game-update-asset-refresh-guide.md)
- [Character illustration and skill audio guide](docs/character-illustration-skill-audio-unpack.md)
- [Dating prefab configuration guide](docs/dating-prefab-unpack.md)
- [Dating entry and plugin mapping guide](docs/dating-native-entries-unpack-and-plugin.md)
- [GluLink asset maintenance guide](docs/glulink-unpack.md)
- Historical updates: [2026-11-22](docs/asset-refresh-2026-11-22.json), [2026-12-03](docs/asset-refresh-2026-12-03.json)

Verify the game version, official IDs, configuration references, and actual file paths before changing assets. Use the manifest generation and asset validation tools under [scripts/](scripts/). When resource paths change, update this README together with the [Chinese README](README.md), retaining compatibility paths or clearly stating migration status.

Continues the asset organization work of [myssal/Brown-Dust-2-Asset](https://github.com/myssal/Brown-Dust-2-Asset).
