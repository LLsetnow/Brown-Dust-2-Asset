# Brown Dust II 游戏更新后的美术资源更新指南

本文说明每次游戏更新后，如何确定新资源的官方来源、解包并同步到本仓库。仓库目录是按浏览和使用整理的，不等同于游戏内的 Addressables 目录；不要依据本仓库的文件夹结构反推游戏包路径。

## 更新时的来源原则

- 以刚更新并启动过的游戏版本为准。Addressables 的 bundle 名、内容 hash 和缓存目录都可能变化；旧文档中的 hash、路径和样本数量只代表当时的构建。
- 资源文件从当前版本的 Addressables bundle、游戏音频银行或官方设计数据库读取。设计数据库负责提供资源 ID、名称、缩略图 key、服装关系、Timeline / FMOD 引用等索引信息。
- 先从当前版本的目录和表中找到资源，再决定是否更新仓库文件。不要仅凭旧 ID、文件名后缀或上一版目录名拼出新路径。
- 游戏安装目录和缓存只读；在临时目录解包和验证，再把确认过的文件复制到仓库。

## 每次更新的基本流程

1. **记录构建信息。** 记下游戏版本、更新日期、所用语言和游戏安装目录。若要同时更新语音，确保相关语言资源已下载并在游戏中加载过。
2. **读取本次 Addressables 目录。** 游戏数据目录下的 `StreamingAssets/aa/catalog.json` 是 bundle 清单；运行时目录也可能有 `%USERPROFILE%/AppData/LocalLow/Gamfs/Brown Dust II/com.unity.addressables/catalog_alpha.json`。从当前目录读取逻辑资源名、bundle 名和当前内容 hash。
3. **按当前目录定位缓存。** 已下载的 bundle 通常在 `Addressable/<m_BundleName>/<m_Hash>/__data`。每次按 catalog 中的新 hash 找缓存；若资源缺失，启动游戏并进入相关页面或语言内容，让游戏先下载该资源。
4. **读取官方设计数据。** 对角色、服装、约会入口、头像 key、语音事件等信息，从当前构建的 common 设计数据库查询对应表，并用游戏版本匹配的 protobuf 类型解析。缓存按只读方式处理。具体的数据库解码和约会表字段见[约会数据解包与原生入口插件说明](./dating-native-entries-unpack-and-plugin.md)。
5. **按资源表定位并解包。** UnityFS bundle 可先解包，再用 UnityPy 等工具读取 `Texture2D`、`TextAsset`、Prefab、Timeline 和 Spine 资源。二进制 `.skel`、`.atlas` 应按原始字节写出；音频按其实际容器和 FMOD 事件关系提取。
6. **导出 ModPreview 可读取的技能演出时间轴（必做）。** 对本次新增或变动的每个带技能演出的服装，必须从当前游戏包导出 ModPreview 视觉时间轴、动态背景图层和带 `visualSignature` 的播放音频清单，而不能只停留在原始 `timelines/source/<id>.json`：
   - 运行 `python scripts/export-cutscene-timelines.py <游戏目录> <临时输出目录> <服装ID>:<修订号>... --catalog <catalog_alpha.json> [--cache <只读旧缓存目录>]`，沿 Addressables 依赖导出 `spine/cutscenes/timelines/<服装ID>.r<修订号>.json`、`backgrounds/cutscene/<sha256>.webp` 与 `spine-4.2/cutscenes/cutscene_char<服装ID>/bg/*.png`，并逐条核验动画名是否存在于对应 `.skel` 文件中。
   - 把验证通过的视觉时间轴与背景复制到仓库后，运行 `node scripts/build-cutscene-audio-timelines.mjs <服装ID>:<修订号>...`，按视觉时间轴计算 `visualSignature`、核对 `sfx` 与 `ja-JP`/`ko-KR` WAV，生成 `audio/cutscene/timelines/<服装ID>.json`、`audio/cutscene/timelines/spine-4.2/<服装ID>.json` 并同步 `audio/cutscene/index.json`。
   - 在 `modpreview.json` 的 `cutsceneRevisions` 中登记 `<服装ID>: <修订号>`，同步更新 `modpreview.json` 与 `modmanager.json` 的 `gameVersion` / `catalogVersion`，并运行 `node scripts/update-catalog-manifest.mjs`。
7. **只同步确认需要更新的文件。** 按下表的仓库目录归档，同时更新 `index.json`、分类索引、映射或缺失清单。新增内容不要覆盖同名但不同变体的资源；移除内容前先确认当前官方表和目录均不再引用它。
8. **核对并留记录。** 对新增和替换文件检查名称、哈希、图片尺寸 / 透明通道、Spine 配套文件、动画名匹配、音频格式 / 时长、`visualSignature` 和索引引用。记录本次游戏版本、catalog、bundle hash、数据表 ID、输出路径和未找到项。

## 资源类别、游戏来源与仓库位置

| 资源 | 当前游戏版本中的来源 | 本仓库同步位置与要点 |
|---|---|---|
| 角色立绘、脸部图、简化图、循环图 | 最新 catalog 中的 `common-illust...` 资源；按 catalog 的资源 key 找 bundle，再导出 `Texture2D`。 | `ui/illust/illust_char/`、`illust_face/`、`illust_simple_char/`、`illust_loop_char/` 等对应目录。按实际 key 和用途分类，不要把不同服装或版本变体合并。 |
| 技能卡立绘 | 最新 catalog 中的 `common-illustskillcard...` bundle，导出 `Texture2D`。 | `ui/illust/illust_skill_char/`。用官方资源名核对角色 / 服装和技能版本。 |
| 头像、角色小图标、服装图标 | 当前设计数据中的 sprite key / 资源路径，以及 catalog 中包含该 key 的 UI bundle。按 key 精确定位；不要只按角色 ID 拼接文件名。 | 依用途归档到 `ui/icon/avatar/`、`ui/icon/icon_char/`、`ui/icon/icon_costume/`、`ui/icon/icon_prestigeskin/` 等现有分类。 |
| 约会列表缩略图 | 当前 `LobbySettingItemTable` 等官方行中的 `IconSpriteName`、`ItemPath` 和文本 ID；图像从对应 UI bundle 取得。某些资源的缩略图后缀与 Lobby ID 不同，必须按表值核对。 | `ui/thumb/thumb_specialIllust/`。同步约会条目时一起更新名称、头像 key 和资源路径索引。 |
| 角色 Spine / 动画 | 最新 catalog 中的 `common-illustspine...` bundle。`.skel` / `.atlas` 来自 `TextAsset`，贴图来自 `Texture2D`。 | `spine/char/<costumeAssetId>/`。服装别名以 `index.json` 的官方映射维护，不要只用显示用的服装 ID 推导目录名。 |
| 约会场景及交互点 | 最新 catalog 中的 `Illust_dating*.prefab` 及关联 Spine / 贴图资源；交互入口 ID 从当前设计数据库的 Lobby 和 Interaction 表读取。保留 censorship 等不同资源路径的变体。 | 场景 Spine 归档在 `spine/illust/illust_dating/`；更新 `index.json` 中 dating、Lobby 和 Interaction 对应关系。Prefab 字段解析和差异注意事项见[约会 prefab 解包说明](./dating-prefab-unpack.md)。 |
| 背景 | 当前角色 / 服装设计数据和场景引用中的背景资源 ID，再从 catalog 找对应 bundle。 | `backgrounds/`，并同步 `index.json` 的 `backgroundIds`、`backgroundsByCostume`。不要按服装编号假定背景编号相同。 |
| 角色点按语音 | 当前 FMOD 银行和角色表里的 `CostumeDesignConceptInfoTable.Profile.NormalLine` 事件；通过 programmer-sound 回调解析实际 FSB 子流名。日语、韩语等语言银行分别核对。 | `audio/char/<语言>/<资源ID>/`；同步 `audio/char` 下的事件映射、语言索引、WAV 哈希和缺失清单。服装 / 语音别名用官方关系映射。 |
| 技能素材音频 | 当前 Addressables 的 `common-sound.../character_skills*.bytes` 等 bundle；TextAsset 内的 FEV 含 FSB5 子流，可按名称和编号导出。 | 原始或单条技能素材归档到 `audio/cutscene/` 对应目录，更新样本名和来源记录。用 vgmstream 解码并核对音频头、格式和时长。 |
| 技能演出 / 过场音效与语音 | `common-cutscenes-character_assets_cutscenes/character/char<id>_*.bundle`（旧版为 `isolated-cutscene<id>...`）中的 Timeline / FMOD GUID，配合当前版本 SoundMaster、Sound 银行及语言银行。完整事件可能混合多个素材，不能把同名 FSB 子流当成最终演出音频。 | `audio/cutscene/`（含 `sfx/`、`ja-JP/`、`ko-KR/`、`timelines/source/`、`timelines/`、`timelines/spine-4.2/` 与 `index.json`）。保存事件路径、Timeline GUID、银行 hash、语言、输出 WAV hash 和时间信息；按完整事件渲染时使用与游戏版本匹配的 FMOD。 |
| 技能演出时间轴与动态背景（ModPreview 可读，必做） | 当前 catalog 中 `CutScene<id>.prefab` 及其完整 Addressables 依赖包（含角色 `texture_*.bundle`、`skeletondata/*.bundle` 与共享 UI/特效材质与贴图包）。通过 `scripts/export-cutscene-timelines.py` 与 `scripts/build-cutscene-audio-timelines.mjs` 提取并验证。 | 视觉时间轴存放在 `spine/cutscenes/timelines/<id>.r<修订号>.json`，动态背景存放在 `backgrounds/cutscene/<sha256>.webp` 与 `spine-4.2/cutscenes/cutscene_char<id>/bg/*.png`，播放音频清单存放在 `audio/cutscene/timelines/<id>.json`（同步写入 `timelines/spine-4.2/<id>.json`），并在 `modpreview.json` 的 `cutsceneRevisions` 中登记修订号后重建 `catalog-manifest.json`。 |
| 约会语音 / 音效 | 当前约会场景事件、设计数据里的银行引用，以及对应音频资源。`audio/dating/index.json` 使用游戏事件 / group 与交互点映射资源；OGG 文件名可能是 hash。 | `audio/dating/` 和 `audio/dating/index.json`。按事件映射更新，不要从场景号猜 OGG 文件名。 |
| 其他 UI、活动和装饰图 | 当前 catalog 与设计表、Prefab 的实际资源 key；只提取本仓库收录或工具使用到的项目。 | `ui/` 下现有对应分类。保留官方资源 key 与仓库文件名的映射，避免只按视觉相似度替换。 |

## 特别容易出错的地方

- **hash 会变。** 不要把旧文档列出的 bundle hash 或 Addressables 缓存目录当成固定地址。先解析本次 catalog，再定位当前 bundle。
- **表值优先于命名猜测。** Lobby ID、InteractionId、CostumeId、PrestigeSkinId、sprite key、服装资源目录和音频 sample 名是不同概念，不能互相简单拼接。
- **场景资源可能有多个变体。** 约会 prefab、censorship 资源、Spine 文件名和游戏入口编号不一定一一对应；从 Prefab 引用和官方表核对。
- **素材与演出不是一回事。** FSB 子流是音频素材；Timeline / FMOD 事件可能组合多个子流、延迟和效果。需要还原实际演出时按事件渲染，并保存事件映射。
- **缓存缺失不等于游戏没有资源。** 先确认语言包、相关页面和本次 catalog 已加载；仍缺失时记录为本机未缓存或待确认，不要静默回退到旧版本文件。
- **只导原始时间轴无法让 ModPreview 播放背景和音频。** ModPreview 依赖 `modpreview.json` 的 `cutsceneRevisions`、`spine/cutscenes/timelines/<id>.r<修订号>.json`、`backgrounds/cutscene/<sha256>.webp` 以及与视觉时间轴 `visualSignature` 严格匹配的 `audio/cutscene/timelines/<id>.json`；缺任一环都会退回裸播 Spine 动画。
- **动态背景和特效骨骼必须按 Prefab 依赖导出并校验。** 背景纹理名可能带空格或位于共享 UI 包（如 `common-imgpiece-*`），不能仅靠文件名下划线过滤；Unity 九宫格（`Image.Type.Sliced` 且 `m_Border` 非零）的黑色遮罩框（如 `Overbg`）在普通四边形渲染下会把边框整片拉黑盖住背景，导出时必须跳过；附加特效骨骼的 `assets.<key>.scale` 必须是相对主骨骼的比例（通常为 `1.0`，而非 Unity 原始 `0.01`）；游戏 Timeline 中残留但在 `.skel` 中不存在的动画名必须过滤并记录，否则 ModPreview 会拒绝加载该演出。
- **注意 FMOD `StopType` 枚举方向。** `FMODEventPlayable.StopType` 为 `0=fadeout`、`1=immediate`、`2=none`。误把 `2` 写成 `fadeout` 会导致 5 秒默认片段提前截断完整技能音效。

## 更新完成检查表

- [ ] 记录了本次游戏版本、更新日期、语言和 catalog 来源。
- [ ] 新资源由本次 catalog / 官方设计数据定位，没有复用过期 hash。
- [ ] 立绘、技能图、头像、约会、背景、音频按实际资源 key 分类，变体分别保留。
- [ ] 所有新增或变动的技能演出已导出 `spine/cutscenes/timelines/<id>.r<修订号>.json`、动态背景 WebP/PNG 和带匹配 `visualSignature` 的 `audio/cutscene/timelines/<id>.json`，且所有动画名已在对应 `.skel` 二进制中核验通过。
- [ ] `modpreview.json` 的 `cutsceneRevisions`、`modmanager.json` 的版本号与 `catalog-manifest.json`（经 `node scripts/update-catalog-manifest.mjs` 生成）已同步更新。
- [ ] `index.json`、`audio/dating/index.json`、角色音频索引和相关缺失清单已同步。
- [ ] 资源引用均能落到文件；图片、Spine 文件组和音频可读取并通过基本格式核对。
- [ ] 记录了未缓存、未解析或待运行时确认的资源，不把它们标成已完成。

## 详细解包文档

- [角色资源、技能音频与演出架构解包](./character-illustration-skill-audio-unpack.md)：Addressables catalog、立绘 / Spine 导出、FSB5、Timeline 和 FMOD。
- [约会 prefab 解包与交互点数据](./dating-prefab-unpack.md)：dating prefab、交互点、场景资源引用和音频索引。
- [约会数据解包与原生入口插件](./dating-native-entries-unpack-and-plugin.md)：官方设计数据库、Lobby / Interaction 记录及字段解析。
