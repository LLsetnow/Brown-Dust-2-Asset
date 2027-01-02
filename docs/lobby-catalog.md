# BD2 2.42.10 原生大厅资源 ID 与分类

来源：本机 2.42.10 官方静态设计缓存 `LobbySettingItemTable`，共 638 行，用对应版本的 protobuf 类型逐条解析，核对 SQL id/type/itemPath 与 protobuf 字段；源文件 SHA-256 未变，SQLite quick_check=ok。没有读取账号库存、下载资源内容、修改游戏或插件。

| Type | 原生枚举 | 含义 | 行数 |
|---:|---|---|---:|
| 1 | Movie | 大厅动画 | 227 |
| 2 | Illust | 特殊插画 | 97 |
| 3 | WallPaper | 壁纸 | 139 |
| 4 | Background | 背景 | 107 |
| 5 | Friendship | 好感度展示 | 68 |

原生数据类型与 LobbySettingUI 页签索引不是同一枚举：页签 LobbyMovie=0、CostumeMovie=1、Illust=2、DatingSpine=3、Wallpaper=4、Friendship=5。Type 2 中有 24 条 InteractionId>0 的记录，实际页面显示由游戏决定。

原生壁纸 ID 1000–1139（没有 1037），全部具有 WallpaperPath。壁纸另有 WallPaperBGLoadType 字段：1=85 条，2=54 条；ProvideType：0=78 条，1=41 条，2=20 条。未将这些未确认的数字枚举赋予臆测业务名称；原始字段、PackId 与 ItemNameTextId 已保留。部分 ID 可能是静态配置或某个活动/版本资源，不能理解为账号已经获得或可自由领取。

文件：
- [wallpapers.json](../lobby/wallpapers.json)：139 条真正的壁纸，含原生 ID、路径、缩略图、分类、子类型、名称文本 ID。
- [index.json](../lobby/index.json)：638 条原生大厅设计记录。
- [classification-index.json](../lobby/classification-index.json)：按 Type、壁纸加载子类型和 ProvideType 分组的 ID 数组。

内布利斯格鲁铃的 20 条奖励（357–375 和 420）属于 Type 2，而不是 Type 3。[格鲁铃映射 CSV](../lobby/glulink-nebris-mapping.csv) 和 JSON 均为静态配置目录，不包含账号解锁情况或素材内容。

## 版本与兼容

本目录是独立的设计索引，不修改现有应用的运行时清单、版本号或解锁状态。源静态目录 SHA-256: a42756bc4da3d81df89a41f620dd1a82b3828a6091faaf80fa2981068e1c3207。
