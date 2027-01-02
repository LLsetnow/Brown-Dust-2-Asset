# Brown Dust 2 素材资源索引

[简体中文（默认）](README.md) · [English](README.en.md)

![Brown Dust 2](header/header.png)

本仓库整理《Brown Dust 2（棕色尘埃 2）》的角色、立绘、技能演出、约会互动、格鲁铃及相关 UI / 音频资源，为 BD2ModManager、BD2ModPreview 和 BD2GluRing 提供统一的资源目录与索引。

> 目录是为查找和兼容性重新整理的结构，并非官方游戏的原始存储结构。本仓库非官方项目；游戏资源的权利归原权利人所有。索引记录的是资源映射，不代表游戏账号拥有或解锁状态。

## 快速索引

| 对象 | 推荐入口 | 主要资源目录 |
| --- | --- | --- |
| 角色与服装 | [characters.json](characters.json)、[index.json](index.json) | [角色立绘](spine-4.2/char/)、[缩略图](ui/illust/illust_inven_char/)、[头像](ui/icon/icon_char/) |
| 技能演出 | [modpreview.json](modpreview.json)、[技能音频索引](audio/cutscene/index.json) | [技能动画](spine-4.2/cutscenes/)、[视觉时间轴](spine/cutscenes/timelines/)、[音频](audio/cutscene/) |
| 约会互动 | [modmanager.json](modmanager.json)、[modpreview.json](modpreview.json)、[约会音频索引](audio/dating/index.json) | [约会动画及配置](spine-4.2/illust/illust_dating/)、[互动配置与音频](audio/dating/) |
| 格鲁铃（GluLink） | [glulink/index.json](glulink/index.json)、[格鲁铃语音索引](audio/glulink/index.json) | [剧情配置](glulink/)、[视频通话](spine-4.2/videocall/)、[UI](ui/glulink/) |
| 大厅壁纸 | [index.json](index.json)、[modpreview.json](modpreview.json)；新分类见下文 | [特殊插画](ui/spec_illust/)、[大厅壁纸](ui/bg/bg_home_wallpaper/)、[缩略图](ui/thumb/thumb_specialIllust/) |
| 背景与其他资源 | [modpreview.json](modpreview.json) | [剧情背景](ui/novel_background/)、[技能背景](backgrounds/cutscene/)、[UI](ui/)、[NPC](spine-4.2/npc/) |

> 路径相对于仓库根目录；表格中的链接指向默认分支目前已有的目录。不同对象可能共用同一份图片、骨骼或音频，不应为了分类重复存储。

## 1. 角色与立绘

先在 [characters.json](characters.json) 查角色和服装 ID；再用 [index.json](index.json) 查询角色对应的现行服装、历史别名、约会、背景和音频。

| 资源类型 | 位置 |
| --- | --- |
| Spine 4.2 动态立绘（`.skel`、`.atlas`、贴图） | [spine-4.2/char/](spine-4.2/char/)，目录通常为 `char<服装 ID>` |
| 旧版 Spine 动画 | [spine/char/](spine/char/)（兼容路径） |
| 普通插画与服装预览 | [ui/illust/illust_char/](ui/illust/illust_char/)、[illust_inven_char/](ui/illust/illust_inven_char/)、[illust_simple_char/](ui/illust/illust_simple_char/) |
| 循环立绘与头像 | [illust_loop_char/](ui/illust/illust_loop_char/)、[ui/icon/icon_char/](ui/icon/icon_char/)、[ui/icon/icon_costume/](ui/icon/icon_costume/) |
| 表情、人脸素材 | [ui/illust/illust_face/](ui/illust/illust_face/) |
| 立绘背景 | [modpreview.json](modpreview.json) 的 `illustrationBackgrounds`，实际图片见 [ui/novel_background/](ui/novel_background/) 和 [ui/bg/novel_background/](ui/bg/novel_background/) |
| 角色语音 | [audio/char/index.json](audio/char/index.json)，日语 [ja-JP/](audio/char/ja-JP/)、韩语 [ko-KR/](audio/char/ko-KR/) |

服装 ID 通常为六位补零字符串，例如 `003393`；角色和服装 ID 不能互换。使用索引实际返回的 `standing_skeleton`、`character_image` 等字段，而不是从角色名猜测文件名。

## 2. 技能演出

| 资源类型 | 位置 |
| --- | --- |
| 技能预览图和图标 | [ui/illust/illust_skill_char/](ui/illust/illust_skill_char/)、[ui/icon/icon_skill/](ui/icon/icon_skill/)、[ui/icon/skillicon/](ui/icon/skillicon/) |
| Spine 4.2 技能动画 | [spine-4.2/cutscenes/](spine-4.2/cutscenes/)，`cutscene_char<服装 ID>/`（含骨骼、图集、贴图及部分 `bg/`） |
| 旧版技能动画 | [spine/cutscenes/](spine/cutscenes/)（兼容路径） |
| 视觉时间轴与修订号 | [spine/cutscenes/timelines/](spine/cutscenes/timelines/)，由 [modpreview.json](modpreview.json) 的 `cutsceneRevisions` 指定 |
| 技能背景及动态层 | [backgrounds/cutscene/](backgrounds/cutscene/)，以及各技能目录内的 `bg/` |
| 技能音频索引 | [audio/cutscene/index.json](audio/cutscene/index.json) |
| 技能语音、音效 | [ja-JP/](audio/cutscene/ja-JP/)、[ko-KR/](audio/cutscene/ko-KR/)、[sfx/](audio/cutscene/sfx/) |
| 音频时间轴 | [audio/cutscene/timelines/](audio/cutscene/timelines/)、[source/](audio/cutscene/timelines/source/)、[spine-4.2/](audio/cutscene/timelines/spine-4.2/) |

视觉与音频时间轴按 `visualSignature` 匹配，不能只凭文件名或角色相同就认为其兼容。

## 3. 约会互动（Dating）

约会互动以场景资源 ID（例如 `illust_dating1`）和原生大厅条目 ID 为索引，二者与具体互动点 ID 不等同。

| 资源类型 | 位置 |
| --- | --- |
| 角色与约会场景映射 | [characters.json](characters.json) 的 `dating`、[index.json](index.json) 的 `datingIds` |
| Manager 原生场景条目映射 | [modmanager.json](modmanager.json) 的 `dating` |
| Preview 骨骼及场景资源匹配 | [modpreview.json](modpreview.json) 的 `datingAssets` |
| 动态约会骨骼、贴图与 prefab 导出配置 | [spine-4.2/illust/illust_dating/](spine-4.2/illust/illust_dating/)，包括场景目录及 `illust_dating*.prefab.json` |
| 旧版约会动画 | [spine/illust/illust_dating/](spine/illust/illust_dating/)（兼容路径） |
| 互动配置、声音映射 | [audio/dating/](audio/dating/) 下的 `illust_dating*.json` 与 [index.json](audio/dating/index.json) |
| 互动语音 | [audio/dating/](audio/dating/) 下按索引映射的 OGG 文件；部分未关联到场景的文件不得凭哈希猜测 |
| 约会壁纸及缩略图 | [ui/spec_illust/](ui/spec_illust/)、[ui/thumb/thumb_specialIllust/](ui/thumb/thumb_specialIllust/)，使用实际壁纸 ID 或索引映射 |

骨骼名称可能带有变体后缀，例如 `illust_dating22_1`、`illust_dating22_2`；请以配置引用为准，不要根据场景编号拼接路径。

## 4. 格鲁铃（GluLink）

格鲁铃是独立的分支剧情、通话和视频通话资源体系。它没有把所有媒体放在 `glulink/` 下，而是通过剧情配置引用统一素材库中的文件。

| 资源类型 | 位置 |
| --- | --- |
| 角色总索引、各 profile 文件入口 | [glulink/index.json](glulink/index.json) |
| 角色目录 | [glulink/profiles/](glulink/profiles/)，每个角色使用 `<profileId>/`，例如 [profiles/1/](glulink/profiles/1/) |
| 分支路线、对话、选择、资源引用 | 每个 profile 的 `route.json` |
| 剧情数据目录与统计 | 每个 profile 的 `catalog.json` |
| 多语言文本 | 每个 profile 的 `text/`（简中、繁中、英语、日语、韩语） |
| VN 视觉演出与动画曲线 | 每个 profile 的 `timeline-visual.json`、`animation-curves.json` |
| 角色语音映射 | 每个 profile 的 `audio.json`；全局索引 [audio/glulink/index.json](audio/glulink/index.json) |
| 格鲁铃日语和韩语语音 | [audio/glulink/ja-JP/](audio/glulink/ja-JP/)、[audio/glulink/ko-KR/](audio/glulink/ko-KR/)，按 profile ID 组织 |
| 视频通话 Spine 骨骼、图集、贴图 | [spine-4.2/videocall/](spine-4.2/videocall/) |
| VN 角色动态立绘 | [spine-4.2/char/](spine-4.2/char/)、[spine-4.2/npc/](spine-4.2/npc/)，由路线表中 Spine 引用确定 |
| 界面、表情、剧情背景 | [ui/glulink/](ui/glulink/)、[ui/illust/illust_face/](ui/illust/illust_face/)、[ui/novel_background/](ui/novel_background/) |
| 格鲁铃壁纸 | [ui/spec_illust/](ui/spec_illust/)，由路线表的 `specialMedia` 引用确定 |

注意：`glulink/` 下的剧情配置并不代表全部官方资源或账户权益；语音范围以 `audio.json` 中声明的语言及收录规则为准。新增角色时维护 profile 索引，不应写死角色与服装 ID。

## 5. 大厅壁纸

大厅壁纸是单独的资源类型，区分主图、缩略图、动画资源及多语言变体。同一个图像可能被约会或格鲁铃引用。

### 默认分支现有资源路径

| 资源类型 | 位置 |
| --- | --- |
| 大厅常规壁纸 | [ui/bg/bg_home_wallpaper/](ui/bg/bg_home_wallpaper/) |
| 特殊插画、约会及格鲁铃壁纸 | [ui/spec_illust/](ui/spec_illust/) |
| 特殊插画缩略图 | [ui/thumb/thumb_specialIllust/](ui/thumb/thumb_specialIllust/) |
| 剧情 / 大厅背景图片 | [ui/novel_background/](ui/novel_background/)、[ui/bg/novel_background/](ui/bg/novel_background/) |
| 可动画的特殊插画、约会壁纸 | [spine-4.2/illust/illust_special/](spine-4.2/illust/illust_special/)、[spine-4.2/illust/illust_dating/](spine-4.2/illust/illust_dating/)；技能演出见第 2 节 |

### 新的大厅分类目录（资源整理分支）

[大厅资源分类目录](https://github.com/LLsetnow/Brown-Dust-2-Asset/tree/feat/lobby-resource-catalog-24210/lobby) 位于独立整理分支，目前未合并到默认分支。其目标目录按官方 `LobbySettingItemTable.Id` 建立索引，包含以下五类：

| 分类目录 | 内容 |
| --- | --- |
| `lobby/movie/` | 演出 / 动画壁纸 |
| `lobby/dating/` | 约会与特殊插画壁纸（官方 Type 2） |
| `lobby/wallpapers/` | 常规大厅壁纸 |
| `lobby/backgrounds/` | 背景 |
| `lobby/illustrations/` | 互动插图（官方 Type 5 Friendship） |

各分类通过索引区分主资源、缩略图、动画引用和语言版本；`lobby/gallery-index.json` 为统一入口，`lobby/legacy-path-map.json` 记录旧路径迁移。动态条目不一定有静态主图；不能将缩略图或 Spine 引用当作完整主图。默认分支继续保留旧路径，直到各消费端完成迁移和兼容性验证。

## 6. 其他资源

- NPC 与怪物：[spine-4.2/npc/](spine-4.2/npc/)、[ui/illust/illust_npc/](ui/illust/illust_npc/)、[ui/illust/illust_boss/](ui/illust/illust_boss/)。
- 头像、地图与公共 UI：[spine/avatar/](spine/avatar/)、[ui/map/](ui/map/)、[ui/minimap/](ui/minimap/)、[ui/atlas/](ui/atlas/)、[ui/icon/](ui/icon/)。
- 对话与特殊演出：[spine-4.2/illust/illust_talk/](spine-4.2/illust/illust_talk/)、[spine-4.2/illust/illust_special/](spine-4.2/illust/illust_special/)。
- 小游戏：[audio/minigames/](audio/minigames/)，以及 [modpreview.json](modpreview.json) 的 `minigames`。

## 7. 根级索引与版本

| 文件 | 说明 |
| --- | --- |
| [catalog-manifest.json](catalog-manifest.json) | 游戏版本、目录版本、同步文件相对路径与 SHA-256；不是全部媒体文件的枚举。 |
| [characters.json](characters.json) | 角色名、服装、站立与技能骨骼、图片和约会编号。 |
| [index.json](index.json) | 以四位补零角色 ID 为键，整合现行服装 ID、历史别名、背景、约会和音频映射。 |
| [modmanager.json](modmanager.json) | Manager 所需的原生约会入口和插件场景映射。 |
| [modpreview.json](modpreview.json) | 立绘背景、约会资源、技能时间轴修订、小型游戏及格鲁铃入口。 |

`index.json` 中的常用字段：

| 字段 | 含义 |
| --- | --- |
| `canonicalCostumeIds` / `costumeIds` | 当前标准服装 ID / 包含历史别名和可用变体的 ID。 |
| `costumeAssetIds` / `spine42CostumeAssetIds` | 在旧版 / Spine 4.2 角色目录中实际存在的资源 ID。 |
| `costumeIdAliases` | 历史或变体 ID 对应的标准服装 ID。 |
| `datingIds` / `datingLobbyIds` / `datingInteractionIds` | 约会场景资源 ID、原生大厅条目 ID、非零互动 ID。 |
| `backgroundIds` / `backgroundsByCostume` | 角色立绘背景 ID 和按标准服装分组的映射。 |
| `audioIds` / `audioEventIds` / `audioFiles` | 角色、技能、约会分类的音频 ID、事件名与对应分类目录下的相对路径。 |

以 [catalog-manifest.json](catalog-manifest.json) 的 `gameVersion` / `catalogVersion` 为当前版本依据。旧客户端的同步清单存在路径白名单，格鲁铃内容通过 `modpreview.json` 的 `glulink.index` 及独立语音索引发现；不要将整个新增媒体目录写入旧版清单。

## 8. 维护指南

- [运行时资源目录规范](docs/runtime-catalogs.md)
- [游戏更新与资产同步指南](docs/game-update-asset-refresh-guide.md)
- [角色立绘与技能音频指南](docs/character-illustration-skill-audio-unpack.md)
- [约会 prefab 配置指南](docs/dating-prefab-unpack.md)
- [约会入口与插件映射指南](docs/dating-native-entries-unpack-and-plugin.md)
- [格鲁铃资源维护指南](docs/glulink-unpack.md)
- 历史更新记录：[2026-11-22](docs/asset-refresh-2026-11-22.json)、[2026-12-03](docs/asset-refresh-2026-12-03.json)

维护时先核对游戏版本、官方 ID、配置引用与实际文件路径；使用 [scripts/](scripts/) 中的清单生成和资源核对工具。资源目录调整时要同时更新本 README 与 [英文 README](README.en.md)，保留兼容路径或明确标记迁移状态。

项目基于 [myssal/Brown-Dust-2-Asset](https://github.com/myssal/Brown-Dust-2-Asset) 的资源整理工作继续维护。
