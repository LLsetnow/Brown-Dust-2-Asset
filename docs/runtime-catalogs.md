# 运行时资产目录

BD2ModManager 读取已安装的游戏版本，在现有素材库根目录同步对应的目录清单。BD2ModPreview 从同一素材库读取角色和预览配置。Manager 本体版本继续通过 GitHub Release 发布。

| 文件 | 内容 |
| --- | --- |
| `catalog-manifest.json` | 游戏版本、配置版本、文件相对路径和 SHA-256 |
| `characters.json` | 角色、服装、立绘、技能骨骼和约会编号 |
| `modmanager.json` | 原生约会入口迁移及插件默认约会配置 |
| `modpreview.json` | 背景、立绘映射、约会骨骼、技能时间轴版本、小游戏以及 GluLink 入口（`glulink`） |
| `index.json`、`audio/*/index.json` | 资产和语音索引（含 `audio/glulink/index.json`） |
| `audio/dating/illust_dating*.json` | 约会互动配置 |
| `glulink/index.json` 与 `glulink/profiles/<profileId>/*` | GluLink 分支叙事/视频通话总表、路线表、按语言拆分文本、VN 时间轴、动画曲线与语音索引（按需拉取；为兼容旧版 `BD2ModManager` 的 `catalog-manifest.json` 路径白名单，`glulink/` 下文件暂不写入 `catalog-manifest.json`，而通过 `modpreview.json` 的 `glulink.index` 与 `audio/glulink/index.json` 发现） |

游戏更新时，更新对应的 JSON 和素材。在 `modmanager.json` 和 `modpreview.json` 中填写相同的 `gameVersion` 与 `catalogVersion`。只修订配表时，保留游戏版本并提高配置版本。

**技能演出时间轴属于每次游戏更新的必做同步项**：

1. 使用 `scripts/export-cutscene-timelines.py` 从当前游戏目录与运行时 `catalog_alpha.json` 导出视觉时间轴 `spine/cutscenes/timelines/<服装 ID>.r<修订号>.json` 及关联的 `backgrounds/cutscene/<sha256>.webp`、`spine-4.2/cutscenes/cutscene_char<服装 ID>/bg/*.png`，并校验所有动画名均存在于对应 `.skel` 文件中。
2. 在 `modpreview.json` 的 `cutsceneRevisions` 中登记 `<服装 ID>: <修订号>`。
3. 使用 `scripts/build-cutscene-audio-timelines.mjs` 按视觉时间轴生成带匹配 `visualSignature` 的 `audio/cutscene/timelines/<服装 ID>.json`（同步写入 `audio/cutscene/timelines/spine-4.2/<服装 ID>.json`）并更新 `audio/cutscene/index.json`。
4. 在仓库根目录运行 `node scripts/update-catalog-manifest.mjs`，再把清单和对应 JSON 随同当期素材一起发布。

**GluLink（格鲁铃）属于每次游戏更新的必检项**：

1. 核对 `GlulinkProfileTable`、剧情表与 Addressables 清单差异，若有新增角色或已有角色修订，按 [GluLink 解包指南](./glulink-unpack.md) 解包并用 `scripts/stage-glulink-profile.py` 增量合并到 `glulink/index.json`、`glulink/profiles/<profileId>/*` 与 `audio/glulink/index.json`。
2. 确认 `modpreview.json` 的 `glulink` 入口与 `gameVersion`/`catalogVersion` 同步，运行 `node scripts/update-catalog-manifest.mjs` 后执行 `node scripts/verify-glulink-assets.mjs` 校验全库引用、OGG 文件头、零本机路径残留与 `catalog-manifest.json` 路径白名单兼容。
3. 在独立播放器项目 `BD2GluRing` 中指向候选/已同步素材库运行 `pnpm test`、`pnpm build` 并实机验证多角色切换与独立进度隔离。

Preview 打开对应技能时读取 `cutsceneRevisions` 指定的视觉时间轴、按需加载其 `textures` 对应的动态背景，并按 `visualSignature` 挂载技能音频。应用重新启动后读取已经同步的目录。旧游戏版本在远端没有匹配时会继续使用本地可用的配表。
