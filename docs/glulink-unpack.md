# Brown Dust II GluLink（格鲁铃）分支叙事、VN 动画与视频通话解包指南

本文档沉淀自 `2.42.10`（2027-01-01）Profile 1（内布利斯 / Nebris）实测解包与归档流程，作为每次游戏版本更新时的**必检项**与可复现操作手册。后续新增或修订格鲁铃角色时，统一按本文档执行解包、差分、校验与 `BD2GluRing` 联动验收。

---

## 1. 每次游戏更新的必检项与新旧差异比对

**每次游戏版本更新都必须主动执行一次格鲁铃检查**，即使官方公告未显式提及新角色，也不得跳过：

1. **检查 `GlulinkProfileTable` 新增与变更**
   - 在只读临时副本中解析当前 `common_v1` 设计库，导出 `GlulinkProfileTable` 全表（关键字段：`Id`、`CostumeId`、`VisibleSkinId[]`、`VoiceBankName`）。
   - 与素材库现有 `glulink/index.json` 的 `profiles[].id` 对照：
     - 出现新 `Id` → 记为「新增格鲁铃角色」，按第 2–7 节全流程解包并接入。
     - 已有 `Id` 的字段或绑定变化 → 记为「已有角色修订」，按第 2–7 节差分更新。
2. **比对已有角色剧情与表结构差异**
   - 对每个已有 `profileId`，提取当前 `GlulinkNodeTable`、`GlulinkMessageTable`、`GlulinkSelectTable`、`GlulinkSnsTable` 的行数、拓扑边数（`NextNodeId`/`PrevNodeId`）与内容哈希，与现有 `glulink/profiles/<profileId>/route.json` 的 `tables` 及 `sourceAudit` 对比。
   - 若对应剧情包（如 Profile 1 对应 `pack21000`，新角色可能位于 `pack21000` 或新增同系列剧情包）的 `StoryTextTable` / `QuestTextTable` / 对话表哈希变化，同步重导五语文本与对话记录。
3. **比对新旧 Addressables 清单与缓存**
   - 按新旧版本的资源清单（`file.json` / `catalog_alpha.json`）筛选以下关键字的 `readableName` 与 `fileHash`（MD5）：
     - `glulink`（UI prefab、图集、VN prefab）
     - `videocall`（`videocall_char*` / `videocall_npc*` UI prefab 与 `skeletondata`）
     - `local_video`（普通日/韩语音银行 `local_video*.bytes`，**跳过 `_r18`**）
     - `pack21000` 及新增格鲁铃剧情包（VN Prefab、Timeline、AnimationClip）
   - 逐项核对缓存文件 `<CacheRoot>/<bundleName>/<hash>/__data` 是否存在且 MD5 与清单一致；缺失时通过客户端资源预载补齐，禁止拿旧版本缓存冒充新版。
4. **明确记录检查结论**
   - 本轮无新增且无修订时，在更新日志中明确记录「GluLink：已核对 `GlulinkProfileTable` 与资源清单，本轮无新增或修订」，不可留白或省略。

---

## 2. 官方数据表只读解析与剧情拓扑生成

游戏设计缓存位于 `%USERPROFILE%\AppData\LocalLow\Gamfs\BrownDust II\Data\t\`（其中 `common_v1` 文件名为 `SHA1(UTF8("common_v1"))` 的大写十六进制，其余剧情包按对应包名同理）。数据库页解码与 Protobuf 解析机制见 [约会数据解包与原生入口插件](./dating-native-entries-unpack-and-plugin.md) 第 2–5 节。

- **只读与清理原则**：仅在临时目录打开解密分析副本，只导出格鲁铃所需表；导出完成后删除临时完整解密库，不读取账号本地进度数据库，不修改游戏安装或缓存目录。

### 2.1 `common_v1` 需解析的表

| 表名 | 关键字段 | 用途与语义 |
| --- | --- | --- |
| `GlulinkProfileTable` | `Id`, `CostumeId`, `VisibleSkinId[]`, `VoiceBankName` | 确定稳定正整数 `profileId`、主服装 ID、可见皮肤与语音银行名 |
| `GlulinkNodeTable` | `Id`, `GlulinkProfileId`, `ContentType`, `ContentId`, `NodeType`, `NextNodeId[]`, `PrevNodeId[]`, `UnlockNodeId[]`, `UnlockSelectDialogTextId`, `NodeLabelText`, `TimeLineName` | 节点拓扑与内容映射：`ContentType` 为 `1=VideoCall, 2=VoiceCall, 3=VisualNovel, 4=VoiceMessage, 5=Message`；`NodeType` 为 `1=Normal, 2=Ending, 3=Prolog` |
| `GlulinkMessageTable` | `Id`, `GroupId`, `MessageStoryTextId[]`, `SpeakerType` | 聊天消息表；实机 `GluLinkNewMessagePopupUI.SetUI` 以 `node.ContentId` 与行索引 `1` 关联消息分组 |
| `GlulinkSelectTable` | `SelectDialogTextId`, `UnlockId[]`, `UnlockType[]`, `UnlockLocalTextId`, `ForceLock` | 分支选择与解锁引用（预览器仅展示显式引用，不模拟高阶账号解锁） |
| `GlulinkSnsTable` | `Id`, `GlulinkProfileId`, `TriggerNodeId`, `ContentQuestTextId`, `ItemSpriteName[]`, `WriterType` | 动态/SNS 线索表（按需审计） |
| `CostumeDesignTable` | `Id`, `IllustName`, `PrefabName` | **VN 与视频通话 Spine 骨骼映射的唯一权威来源** |
| `NameTextTable` | `Id`, `Text`, `TextCn`, `TextTw`, `TextEn`, `TextJp` | 角色与配角多语言显示名 |

### 2.2 剧情包（如 `pack21000`）需解析的表

- `VisualNovelDialogTable`：VN 演出逐行对话、角色服装 ID、站位槽位（slot）、镜头焦点（camera focus）、表情/口型动作、背景 `BgIllust`、特殊插画 `SpecialIllust`、内联选项组、条件行与语音 ID。
- `VoiceCallDialogTable`：语音通话与语音消息对话行及语音 ID。
- `VideoCallDialogTable`：视频通话对话行、服装 ID、骨骼动作映射与语音 ID。
- `StoryTextTable` 与 `QuestTextTable`：提取全部被引用的文本 ID，按 5 种语言拆分：
  - `ko-KR` ← `Text`
  - `zh-CN` ← `TextCn`
  - `zh-TW` ← `TextTw`
  - `en-US` ← `TextEn`
  - `ja-JP` ← `TextJp`

### 2.3 拓扑与数据一致性校验

导出原始中间产物（如 `glulink-actual-tables.json`、`glulink-localization.json`）时必须满足：

- SQLite 索引列与 Protobuf 解码字段 100% 一致。
- `NextNodeId` 与 `PrevNodeId` 双向对称，无悬空节点；若存在带后继边的 `Ending` 节点（例如 Profile 1 中节点 `44`、`97` 指向 `98`），原样保留边关系。
- 全部 `ContentType == 3` 节点的 `TimeLineName` 均能精确匹配到当前版本缓存中的 VN Prefab；全部 `ContentType == 5` 节点均能匹配到 `GlulinkMessageTable` 分组。
- 所有被引用的 `StoryTextId`、内联选项组与条件行前驱索引 0 缺失。

---

## 3. 视觉资源、Spine 4.2 骨骼与官方映射校验

### 3.1 骨骼映射（严禁凭编号猜测）

- **视频通话骨骼**：通过 `VideoCallDialogTable` 中的服装 ID 查询 `CostumeDesignTable.IllustName`，再按 Addressables 依赖提取完整 `.skel`、`.atlas` 与图集 PNG，归档至 `spine-4.2/videocall/<stem>/`。
  - **2.42.10 实测反例**：`3393001` 对应的权威 `IllustName` 是 `videocall_char003393_02`，而 `3393002` 对应 `videocall_char003393_01`（与数字尾号相反）。按编号猜测会导致 `videocall_char003393_01` 缺失 24/43 个动作；改为查 `CostumeDesignTable.IllustName` 后，全部 6 套骨骼 205 条动作映射 0 缺失。
- **VN 演出骨骼**：同样以 `CostumeDesignTable.IllustName` 定位角色/NPC 骨骼（Spine 4.2），解析 `.skel` 二进制校验全部请求动作（运行时轨道 0 为 `idle`，轨道 1 为表情或 `_talk` 动作）。
  - 归档至既有规范目录 `spine-4.2/char/<stem>/` 或 `spine-4.2/npc/<stem>/`，不复制到 `glulink/` 下。
  - 与仓库 `HEAD` 逐字节去重：已有相同文件直接引用既有路径；仅补齐缺失文件或确属官方新版升级的骨骼（例如 `2.42.10` 中 `char003303` 新增了 VN 表情动画）。
  - 预载未实装服装（如 `003383`）可存放骨骼供 GluLink 引用，但**不得写入** `characters.json`。

### 3.2 图片与特效贴图归档边界

所有贴图按文件名与用途归档至规范目录，并与仓库 `HEAD` 去重（已存在且一致的文件不重复拷贝）：

| 文件前缀 / 用途 | 仓库归档路径 | 说明 |
| --- | --- | --- |
| `glulink_*.png`、`vn-*.png` | `ui/glulink/` | GluLink 专属 UI（Logo、通话按钮、对话气泡、锁、节点边框等）及 VN 特效贴图（如 `vn-screen-overlay.png`、`vn-eye-add.png`、`vn-eye-black.png`） |
| `novel_background_*.png` | `ui/novel_background/` | VN 场景背景图（复用既有目录） |
| `SpecialIllust*.png` | `ui/spec_illust/` | 剧情引用的标准特殊插画（复用既有目录；不提取隐藏变体） |
| `illust_face*.png` | `ui/illust/illust_face/` | 角色头像与表情图（复用既有目录） |
| `illust_npcface*.png` | `ui/illust/illust_npc/` | NPC 头像表情图（复用既有目录） |

---

## 4. VN Prefab 布局、视觉时间轴与动画曲线提取

1. **校验 Bundle 完整性**：读取每个 VN Prefab bundle 前先比对 MD5 与当前 manifest 的 `fileHash`；同时加载当前构建的 `StreamingAssets/aa/*_monoscripts.bundle` 与 `UnityPy.helpers.TypeTreeGenerator`（传入当前 Unity 版本，2.42.10 为 `2022.3.62f2`）。
2. **提取场景布局与视觉时间轴（`timeline-visual.json`，格式 `glulink-visual-timeline-v1`）**：
   - 从每个 `novel_glulink_visualnovel_*.prefab` 读取槽位布局（2.42.10 全部 61 个 Prefab 一致：6 个 450 单位角色槽位、11 个 225 单位镜头焦点、2700 单位轨道、1.4 角色缩放）。
   - 解析 `TimelineAsset` 中的手动对话标记段（markers）与非音频视觉轨道时间记录，校验全部段落 ID 均可落到实际对话行。
3. **提取动画曲线（`animation-curves.json`，格式 `glulink-animation-curves-v1`）**：
   - 预索引当前 manifest 中 `readableName` 含 `/animation/` 且含 `visualnovel` 或 `glulink` 的全部 `AnimationClip`（按 `(CAB, PathID)` 建表）。
   - 遍历每个 VN Prefab 中的 `PlayableDirector.m_SceneBindings`，解析未静音的 `AnimationTrack` 与 `ActivationTrack`：
     - `ActivationTrack` 保留启停时间、外推模式与混合参数。
     - `AnimationTrack` 经 `AnimationPlayableAsset.m_Clip` 按 `(CAB, PathID)` 查找源 `AnimationClip`，解码 `m_StreamedClip`（三次多项式系数 `[time, a, b, c, value]`）、`m_DenseClip`（稠密采样）与 `m_ConstantClip`，并通过 `CRC32(relativePath)` 绑定到目标层级节点的变换/尺寸/颜色属性（如 `position.*`、`scale.*`、`m_AnchoredPosition.*`、`m_SizeDelta.*`、`m_Color.a`、`m_Alpha`）。
   - 核对未解析 clip 与解码错误均为 `0`。
4. **提取 `Screen` / `eye` 视觉特效层级**：
   - 对含 `Screen` 或 `eye` 轨道的 VN Prefab，沿 `RectTransform` 父子链递归解析锚点、尺寸、枢轴、缩放与 `Image`/`RawImage` 引用的贴图及颜色，写入 `animation-curves.json` 对应节点的 `effects` 数组，并核对所需 `vn-*.png` 已导出至 `ui/glulink/`。

---

## 5. 日语与韩语普通语音解包与 OGG 转码

- **语音来源**：从当前版本的本地化语音 bundle 提取普通语音库（以 Profile 1 为例）：
  - 日语（`ja-JP`）：`localize-localizesound-localvoice_jp_assets_localvideocall_jp/local_video003303_jp.bytes`
  - 韩语（`ko-KR`）：`localize-localizesound-localvoice_assets_localvideocall/local_video003303.bytes`
- **严格过滤规则**：
  - **严禁提取 `_r18` 语音库**（`audio.json` 显式标记 `"voiceOnly": true, "r18Excluded": true`）。
  - 不提取游戏 BGM 或环境音效进入 `audio/glulink/`。
- **FSB5 解码与转码**：
  1. 从对应 bundle 的 `TextAsset` 写出原始 `FSB5` 二进制文件（文件头前 4 字节为 `FSB5`）。
  2. 直接解析 FSB5 头部名称表获取每个 1-based 子流名，调用 `vgmstream-cli` 解码为临时 PCM WAV，再调用 `ffmpeg` 压缩为 Ogg Vorbis（`-c:a libvorbis -q:a 4`，保留 24kHz 单声道）：
     ```bash
     vgmstream-cli -s <1-based-index> -o <tmp.wav> <bank.fsb>
     ffmpeg -y -loglevel error -i <tmp.wav> -vn -c:a libvorbis -q:a 4 <out.ogg>
     ```
  3. 逐条检查输出 `.ogg` 存在且体积有效（>= 500 字节）、记录原始 WAV 精确时长，随后删除临时 WAV。
  4. 双向比对 `ja-JP` 与 `ko-KR` 的语音条目集合，差异需显式核实并记录。

---

## 6. 暂存归档、索引更新与自动化校验命令

仓库提供两套无硬编码本机路径的通用脚本，用于多角色增量归档与全库校验：

### 6.1 暂存归档脚本：`scripts/stage-glulink-profile.py`

将单个角色的原始解包目录（含 `glulink-actual-tables.json`、`glulink-localization.json`、`glulink-timeline-visual.json`、`glulink-animation-curves.json`、`catalog.json`、`spine/`、`media/`，以及双语 WAV 目录或 FSB5 文件）规范化整理到独立暂存目录，并自动与现有 `glulink/index.json` 和 `audio/glulink/index.json` 合并（保留其他既有角色）：

```bash
python scripts/stage-glulink-profile.py \
  --profile-id <正整数ProfileID> \
  --costume-id <保留前导零的6位服装ID> \
  --name-text-id <NameTextTable角色名ID> \
  --src <原始解包工作目录> \
  --asset-repo <Brown-Dust-2-Asset仓库路径> \
  --stage-out <独立暂存输出目录> \
  --game-version <游戏版本，如 2.42.10> \
  --catalog-version <目录版本，如 2026.12.31.2> \
  --ja-source <日语语音bundle相对来源路径> \
  --kr-source <韩语语音bundle相对来源路径> \
  --ja-wav-dir <已解码日语WAV目录> \
  --kr-fsb <韩语FSB5路径> \
  --vn-copy <源子目录=目标仓库目录，可重复，如 vn_char003303=spine-4.2/char/char003303>
```

> 说明：
> - `--ja-wav-dir` 与 `--ja-fsb` 二选一；`--kr-wav-dir` 与 `--kr-fsb` 二选一。
> - `ffmpeg` 与 `vgmstream-cli` 默认从 `PATH` 查找，也可通过 `--ffmpeg`、`--vgmstream` 显式指定可执行文件路径。
> - 脚本会自动跳过与 `git HEAD` 同路径已存在且字节一致的公共媒体，并在结束前强制扫描所有输出 JSON，若检出任何本机绝对路径（如驱动器盘符或用户目录）立即报错中止。

### 6.2 同步索引与重建清单

将暂存目录中核对无误的文件复制到干净的 `Brown-Dust-2-Asset` 分支工作树后：

1. 核对 `modpreview.json` 包含：
   ```json
   "glulink": {
     "index": "glulink/index.json",
     "audioIndex": "audio/glulink/index.json"
   }
   ```
   并与 `modmanager.json` 保持相同的 `gameVersion` 与 `catalogVersion`。
2. 重建 `catalog-manifest.json`：
   ```bash
   node scripts/update-catalog-manifest.mjs
   ```
   **兼容红线**：`catalog-manifest.json` 中必须包含 `audio/glulink/index.json`，且**不得**包含 `glulink/*` 路径（兼容旧版 `BD2ModManager` 的路径白名单）。
3. 运行全库 GluLink 自动化完整性校验：
   ```bash
   node scripts/verify-glulink-assets.mjs
   ```
   该脚本会校验：
   - `glulink/index.json` 角色 ID 唯一性与必填文件映射
   - 每个角色的 `route.json`、`timeline-visual.json`、`animation-curves.json`、`audio.json`、`catalog.json` 及 5 种语言 `text/*.json` 格式与 `profileId` 一致性
   - 所有引用的贴图、视频通话/VN Spine（`.skel` / `.atlas` / 图集 PNG）及 `ja-JP` / `ko-KR` OGG 文件均真实存在、非空且带合法 `OggS` 文件头
   - `audio/glulink/index.json`、`modpreview.json`、`catalog-manifest.json` 的一致性、SHA-256 与白名单合规
   - 所有 GluLink JSON 零本机绝对路径残留

---

## 7. 独立项目 `BD2GluRing` 联动验收与多角色回归

素材库变更合并或就绪后，必须在独立播放器项目 `BD2GluRing`（仓库 `LLsetnow/BD2GluRing`）中针对候选/已同步素材库完成联动验收：

1. **配置素材根目录**：在 `BD2GluRing` 中通过 `.env.local` 或环境变量设置 `BD2_ASSET_ROOT=<候选或已同步的 Brown-Dust-2-Asset 路径>`。
2. **自动化测试与构建**：
   ```bash
   pnpm test
   pnpm build
   ```
   > Windows PowerShell 如遇 `pnpm.ps1` 执行策略限制，可改用 `cmd /c pnpm test`、`cmd /c pnpm build`，或直接运行 `node --env-file-if-exists=.env.local --test tests/*.test.mjs`。
   - 必须确认**真实素材库测试用例已实际执行（非 skipped）**，包括路由图、分支选项、桌面地图布局与多角色配置测试。
3. **实机预览与多角色独立进度回归**：
   - 重启本地预览服务（`pnpm start`，访问 `http://127.0.0.1:1437/gluring/`；如通过 Tailscale 预览则同步复验内网地址）。
   - **单角色必验**：五种语言切换无缺字、日语与韩语普通语音可播、VN 角色 Spine 表情/口型与动画曲线及特效层正常、全部视频通话 Spine 4.2 正常播放、PC 横屏与手机竖屏切换正常。
   - **多角色切换与进度隔离回归**（当 `glulink/index.json` 含 2 个及以上角色，或配合模拟多角色测试时）：
     - 在角色 A 推进章节、做出分支选择并标记已读，切换至角色 B 推进不同节点，再切回角色 A 并刷新浏览器页面。
     - 确认各角色的 `gluring.progress.<profileId>`、已读状态、分支选择与播放位置互不覆盖。
     - 核对主角色头像与配角 `contacts`（`NpcProfileId -> {avatarKey, nameTextId}`）名称及头像显示正确。

---

## 8. 2.42.10 Profile 1（内布利斯）基线参考

以下为 `2.42.10`（`catalogVersion: 2026.12.31.2`，PR #15 / `57df705c`）实测归档的 Profile 1 基线数据，供后续版本增量比对使用：

| 项目 | 2.42.10 基线数值 | 归档位置 |
| --- | --- | --- |
| 角色 Profile | `id: 1`, `key: "profile-1"`, `costumeId: "003303"`（内布利斯） | `glulink/index.json` |
| 节点与拓扑 | 100 节点（1 Prolog / 94 Normal / 5 Ending）、106 边、24 分支选择、306 聊天消息（16 分组） | `glulink/profiles/1/route.json` |
| 剧情对话行 | VN 2,608 行（61 组）、语音通话/消息 287 行（17 组）、视频通话 190 行（6 组）、内联选项 707 组 | `glulink/profiles/1/route.json` |
| 五语文本 | `story` 3,382 条、`quest` 204 条、`names` 13 条（`ko-KR`/`zh-CN`/`zh-TW`/`en-US`/`ja-JP`） | `glulink/profiles/1/text/*.json` |
| VN 时间轴与曲线 | 61 个 Prefab、868 动画片段、223 激活片段、2,981 数值通道、80 Screen + 24 eye 特效层 | `glulink/profiles/1/{timeline-visual,animation-curves}.json` |
| 视频通话 Spine 4.2 | 6 套（`videocall_char003383_01~03`、`videocall_char003393_01~02`、`videocall_npc300701_01`），205/205 动作命中 | `spine-4.2/videocall/` |
| VN 演出 Spine 4.2 | 4 套（`char003303`、`char003383`、`char003393`、`npc300701`），132/132 动作命中 | `spine-4.2/char/`、`spine-4.2/npc/` |
| 视觉媒体 | 26 背景、18 头像表情、19 特殊插画、15 专属 UI、3 特效贴图 | `ui/novel_background/`、`ui/illust/`、`ui/spec_illust/`、`ui/glulink/` |
| 双语普通语音（非 R18） | `ja-JP` 1,578 条 + `ko-KR` 1,578 条（Ogg Vorbis `-q:a 4`，24kHz 单声道） | `audio/glulink/{ja-JP,ko-KR}/1/`、`audio/glulink/index.json` |
