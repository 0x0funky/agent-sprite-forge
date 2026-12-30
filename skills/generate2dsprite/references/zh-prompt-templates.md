# 国风游戏中文提示词模板库

> 数据：[zh-templates.json](zh-templates.json)｜命令行：[zh_templates.py](../scripts/zh_templates.py)｜所属 skill：[generate2dsprite](../SKILL.md)
>
> 按题材挑一个模板，把 `{subject}`、`{action}` 等占位符填成你的角色、动作与配色，得到一段可直接粘贴给中文图像/视频模型的提示词。本库只产出提示词文本，不调用生成、不改动任何资产。

## 1. 定位与边界

**是什么**

- 一个中文提示词模板库：30 个模板，覆盖 8 个国风题材与 5 种用途，面向像素、Q 版与 HD-2D 的 2D 游戏美术方向（[prompt-rules.md](prompt-rules.md) 的风格行与背景/负面约定）。
- 一份机器可读数据（[zh-templates.json](zh-templates.json)）加一个仅用标准库的命令行（[zh_templates.py](../scripts/zh_templates.py)）：`list` 挑模板、`show` 看默认值、`render` 填占位符、`genres` 看题材。
- 提示词按本仓写法组织：任务与画幅 → 画风 → 主体与服饰 → 配色 → 机位/构图 → 光照 → 动作逐帧/时间线 → 帧表约束/背景 → 负面约束。角色类资产用纯色抠像底并写明"后期抠像为透明通道"；帧表写明行×列、阅读顺序、统一比例与机位、每格约 15% 安全边距且不越格；卡面/立绘/地图写完整背景。

**不是什么**

- 不生成图片或视频：`render` 只输出文本，不联网、不调用 `route_media.py`、不读写资产目录（唯一的写操作是 `--output` 写出的新文件）。
- 不自动接入任何脚本：不会自动喂给 `master_still.py`、`plan_guide.py`、`route_media.py` 或视频流程；衔接方式见第 7 节，需要人工或 Agent 把渲染结果写成 prompt 文件再传入/粘贴。
- 不替代 `plan_guide.py`（构图引导）、`master_still.py`（角色身份母版）、`video2dsprite`（角色动作视频）与各 QC 脚本。
- 不保证出图质量或"一次过"：模板是高质量起点，仍要按仓内流程看片、QC、重出。

## 2. 快速开始

以下 `python` 指仓库可用的 Python；`<skill-dir>` 指本 skill（`generate2dsprite`）所在目录。在 PowerShell 5.1 中：

```powershell
# 看题材与模板数量
python "<skill-dir>/scripts/zh_templates.py" genres

# 挑模板：修仙题材的动作帧表
python "<skill-dir>/scripts/zh_templates.py" list --genre 修仙 --use sheet

# 按标签挑（如"动作"列出 12 个动作帧表；"特效""场景""卡面"等标签见 list --format json）
python "<skill-dir>/scripts/zh_templates.py" list --tag 动作

# 看一个模板的默认值、占位符、逐帧提示与原始提示词
python "<skill-dir>/scripts/zh_templates.py" show xianxia-yujian-flight

# 渲染：默认变体 / 指定 seed 的变体
python "<skill-dir>/scripts/zh_templates.py" render xianxia-yujian-flight
python "<skill-dir>/scripts/zh_templates.py" render xianxia-yujian-flight --seed 7

# 覆盖主体、动作与画风，并落盘成 UTF-8 prompt 文件（不覆盖已有文件）
python "<skill-dir>/scripts/zh_templates.py" render wuxia-draw-sword `
  --set "subject=一位独臂刀客" --set "action=拔刀斩" --style "水墨写意风" `
  --output run/prompt.txt
```

> **编码提示（PowerShell 5.1）**：本脚本始终输出 UTF-8，不看控制台代码页；但 PowerShell 的 `>` 重定向会把文本写成 UTF-16。需要保存 prompt 文件请用 `--output PATH`（UTF-8 无 BOM，拒绝覆盖已有文件，并自动创建父目录），或 `| Out-File -Encoding utf8`。`route_media.py --prompt-file` 需要 UTF-8 文本；带 BOM 的文件是否被接受取决于具体 provider 路由，建议统一用 `--output` 写出的无 BOM 文件。

## 3. 题材、用途、档位与方向

当前共 **30** 个模板、**8** 个题材：sheet 16；still 5；map 5；portrait 3；video 1；方向：hd2d 18 / pixel 8 / chibi 4；档位：draft 5 / standard 15 / hero 10。

### 3.1 题材（`--genre`）

| 题材 ID | 题材 | 模板数 | `--genre` 可用别名 | 说明 |
|---|---|---|---|---|
| xianxia | 修仙/仙侠 | 7 | 修仙、仙侠、xianxia | 御剑、结印、渡劫、炼丹、御符等修真体系；飘逸衣袍、灵光与法器是主要视觉母题。 |
| wuxia | 武侠/江湖 | 7 | 武侠、江湖、wuxia | 剑客侠女、刀客镖师；重身法、招式起承转合与布料动势，不依赖华丽法术。 |
| guofeng | 国风/古风 | 3 | 国风、古风、guofeng、仕女、水墨 | 仕女、灯市、水墨与工笔重彩；强调留白、写意笔触与雅致配色。 |
| sanguo | 三国/历史 | 2 | 三国、历史、sanguo、战场 | 重甲武将、攻城战场与烽火烟尘；厚重材质、写实头身比与戏剧性光比。 |
| zhiguai | 志怪/山海 | 3 | 志怪、山海、山海经、zhiguai、妖灵、异兽 | 山海异兽、妖灵精怪与秘境古刹；非人比例、幽微气质与冷调氛围。 |
| cyber | 赛博国潮 | 3 | 赛博国潮、赛博、国潮、cyber、cyber-guochao | 飞檐霓虹、全息符箓与机能中式；高饱和霓虹撞色与不透明硬边发光表现。 |
| tianyuan | 田园/经营 | 2 | 田园、经营、tianyuan、种田、家园 | 农舍村舍、菜畦稻田与 Q 版掌柜；暖色阳光、有限暖调色板与四分之三俯视地图。 |
| card | 放置卡牌 | 3 | 放置卡牌、卡牌、card、放置 | SSR 卡面、技能特效爆发与 Q 版待机循环；卡面预留 UI 空白，特效与人物分层制作。 |

`--genre` 接受题材 ID、完整中文名、别名或能唯一命中的子串：`xianxia`、`修仙/仙侠`、`修仙`、`仙侠` 等价；`--genre 赛博` 命中"赛博国潮"。未知题材会报错退出 1。

### 3.2 用途（`--use`）

| `--use` | 名称 | 说明 |
|---|---|---|
| `sheet` | 帧表/序列图 | 一格一帧的网格序列图：角色动作、技能、特效与生物待机；提示词写明行×列、阅读顺序、格内安全边距与不越格。 |
| `still` | 静帧/大师主图 | 单一角色、单一姿态的全身主图（方形单图）；作为多动作帧表与图生视频的身份母版。 |
| `map` | 场景/地图底图 | 铺满画幅的横版或俯视场景美术；只出画面，可玩地图的碰撞、出口与路线另由 generate2dmap 生成。 |
| `portrait` | 立绘/卡面/头像 | 半身或卡面构图的人物立绘：对话立绘、图鉴立绘与放置卡牌 SSR 卡面；卡面预留 UI 空白但不画卡框与文字。 |
| `video` | 图生视频运动提示词 | 给图生视频模型的中文运动 brief：锁定镜头、根位置与纯色背景，只让身体与服饰按时间线运动。 |

`--use` 接受 ID 或中文名/子串：`sheet`、`帧表/序列图`、`帧表` 等价。未知用途会报错退出 1。

### 3.3 档位（`tier`）

| `tier` | 名称 | 说明 |
|---|---|---|
| `draft` | 草图/轻量资产 | 低风险、低成本的日常素材：受击帧、小特效、NPC 与卡牌小动画；仍须满足帧表与抠像规范。 |
| `standard` | 标准游戏资产 | 常规上线的角色动作、场景、立绘与特效；完整遵守帧表、构图与负面约束。 |
| `hero` | 高光/主角资产 | 主角大师静帧、终极技能与 SSR 卡面；构图层级、光比与细节密度最高，建议多出几版再筛选。 |

档位是资产投入档：`draft` 用于受击帧、小特效、NPC 等日常素材；`standard` 是常规上线资产；`hero` 是主角大师静帧、终极技能与 SSR 卡面，建议多出几版再筛。档位不改变提示词结构，只体现在细节密度与重出建议上。

### 3.4 画风方向（`direction`）

| `direction` | 名称 | 说明 |
|---|---|---|
| `hd2d` | HD-2D 手绘 | 仓内默认完成度：高分辨率手绘插画、干净深色描边、赛璐璐上色；对应 prompt-rules 的 HD 画风行（hibit 扁平无描线方向用 --style 覆盖，不在默认模板内）。 |
| `pixel` | 16-bit 像素 | 经典 16-bit 像素美术方向；提示词只描述像素画风，不要求逻辑像素网格与十六进制色表，成品再走 pixel_reduce.py / palette_tool.py / pixel_look.py 完成真正的像素化与限色。 |
| `chibi` | Q 版 | 二头身（备选三头身）的圆润 Q 版比例；适合经营、放置卡牌与轻量技能动画。 |

`direction` 决定模板 `style` 占位符的默认风格行：`hd2d` 默认"高级 HD-2D 游戏美术"（另有厚涂、工笔设色两套 `--seed` 备选）；`pixel` 默认 16-bit 像素美术（另有一套备选）；`chibi` 默认 Q 版二头身（另有约三头身备选）。像素方向只描述像素画风，**不写逻辑像素网格、不写十六进制色表**：真正的像素化与限色由 `pixel_reduce.py` / `pixel_look.py` / `palette_tool.py` 在出图后完成（[pixel-looks.md](pixel-looks.md)、[palette-and-pixels.md](palette-and-pixels.md)）。仓内 hibit 扁平无描线方向不在模板默认里；需要时用 `--style` 按 [hibit.md](hibit.md) 的规则覆盖。

## 4. 模板索引

每个模板的 `use` 决定产出形态：

- `sheet`：一图多格的帧表（角色动作、技能、特效、异兽待机）；提示词写明行×列、阅读顺序、格内安全边距与不越格。
- `still`：1:1 单角色全身主图，作为身份母版（后续可走 `master_still.py` / 图生视频）。
- `map`：铺满画幅的场景美术底图（横版街景/战场/秘境，或俯视田庄）；不含碰撞与可玩数据。
- `portrait`：半身立绘或 3:4 卡面，预留 UI 空白但不画卡框、标题、数值与文字。
- `video`：图生视频的中文运动 brief，锁定镜头与根位置，只让身体与服饰按时间线运动。

### 修仙/仙侠（7）

| ID | 名称 | 用途 | 方向 / 档位 | 说明 |
|---|---|---|---|---|
| `xianxia-yujian-flight` | 御剑飞行 · 六帧动作表 | `sheet` | hd2d / hero | 仙侠剑修的御剑飞行六帧分解：蓄势、起剑、升空、疾行、回转、收势，含飞剑、飘带与一线剑光，适合作为主角御剑技能的原始帧表。 |
| `xianxia-meditation` | 打坐吐纳 · 四帧循环帧表 | `sheet` | pixel / standard | 道士打坐吐纳的四帧呼吸循环：静坐、纳气、聚息、吐气，动作克制、剪影稳定，可直接作为待机或修炼循环帧表；青烟用不透明浅色小块点到为止。 |
| `xianxia-hand-seal` | 结印施法 · 六帧动作表 | `sheet` | hd2d / hero | 女修结印施法的六帧技能分解：起势、合掌、结印、蓄灵、施放、收势，掌间符印与灵光同格呈现，适合作为法术技能的原始动作表。 |
| `xianxia-tribulation` | 渡劫飞升 · 八帧动作表 | `sheet` | hd2d / hero | 剑修渡劫飞升的八帧高光技能：凝神、警觉、承雷、光裂、硬抗、蓄势、破境、飞升，雷弧与金色灵光同格收束，适合作为终极技能的原始帧表。 |
| `xianxia-alchemy` | 炼丹 · 四帧互动帧表 | `sheet` | chibi / standard | Q 版小丹修与三足丹炉的四帧互动：生火、控火、开炉、丹成，丹火由橙红转青金，人物与丹炉位置固定，适合生活技能或经营玩法。 |
| `xianxia-talisman` | 御符 · 四帧动作表 | `sheet` | pixel / standard | 符修御符的四帧技能分解：取符、诵诀、掷符、成阵，符纸符纹以抽象笔画表现且不越格，适合作为符箓技能或投掷道具技能的原始帧表。 |
| `xianxia-master-still` | 仙侠剑修 · 大师静帧 | `still` | hd2d / hero | 仙侠主角的大师静帧：全身待机站姿、七头身比例、月白青碧鹤氅与背负古剑，方形单图、纯色抠像底，是多动作帧表与图生视频的身份主图。 |

### 武侠/江湖（7）

| ID | 名称 | 用途 | 方向 / 档位 | 说明 |
|---|---|---|---|---|
| `wuxia-draw-sword` | 拔剑 · 四帧动作表 | `sheet` | pixel / standard | 江湖剑客拔剑的四帧分解：按剑、顶鞘、出鞘、定势，只画身体与出鞘动作，不附带挥砍弧光，适合战斗起手或攻击前摇。 |
| `wuxia-sheath-sword` | 收剑 · 四帧动作表 | `sheet` | pixel / standard | 侠女收剑归鞘的四帧分解：反手、对鞘、归鞘、按剑，强调鞘口对位与重心回正，适合作战结束、存档或待机过渡帧。 |
| `wuxia-qinggong` | 轻功 · 六帧动作表 | `sheet` | hd2d / hero | 江湖少侠施展轻功的六帧分解：蓄力、起跳、腾空、踏风、翻身、落地，不画地面、屋檐与速度线，只靠身体姿态与披风飘带表达腾空感。 |
| `wuxia-palm-strike` | 出掌 · 四帧动作表 | `sheet` | chibi / standard | Q 版小侠客出掌的四帧技能：蓄力、转腰、推掌、收势，掌风以一道硬边弧线同格表现，适合轻量格斗或放置卡牌技能动画。 |
| `wuxia-sword-dance` | 舞剑 · 八帧动作表 | `sheet` | hd2d / hero | 侠女月下舞剑的八帧高光动作：起势、两次挽花、弓步平斩、回身撩剑、腾步点剑、收剑、吐纳，广袖与剑穗给足画面，不依赖半透明残影。 |
| `wuxia-hurt` | 受伤 · 四帧动作表 | `sheet` | pixel / draft | 江湖刀客受击的四帧：受击后仰、踉跄、稳身、喘息，不画血腥与击打特效，伤处以暗红与破损衣料示意，适合战斗受击或受击后的虚弱势。 |
| `wuxia-master-still` | 江湖刀客 · 大师静帧 | `still` | hd2d / hero | 江湖刀客的大师静帧：竹斗笠、赭红披风、厚背长刀与酒葫芦，黄昏侧光塑形，方形单图、纯色抠像底，可作为武侠主角的身份主图与后续动作帧表的母版。 |

### 国风/古风（3）

| ID | 名称 | 用途 | 方向 / 档位 | 说明 |
|---|---|---|---|---|
| `guofeng-dialogue-portrait` | 国风仕女 · 对话立绘 | `portrait` | hd2d / standard | 国风仕女的半身对话立绘：团扇半掩、发髻步摇与并蒂莲团扇，复合花色背景与视线方向留白，适合 AVG 对话、角色详情页或头像裁切。 |
| `guofeng-ink-fx` | 水墨剑气 · 特效帧表 | `sheet` | hd2d / standard | 无人物、无兵器实体的纯水墨剑气特效帧表：聚墨、起笔、斩出、翻卷、化形、消散六帧，墨色三阶加一线冷白高光，与人物动作帧表分开生成、分层叠加。 |
| `guofeng-street-map` | 上元灯市 · 古街场景 | `map` | hd2d / standard | 上元灯节夜晚的江南古街横版场景：青石板长街、黛瓦白墙楼阁、红灯笼与石拱桥画舫，三层纵深与清晰主通道，适合主城、剧情背景或 generate2dmap 的 HD-2D 底图。 |

### 三国/历史（2）

| ID | 名称 | 用途 | 方向 / 档位 | 说明 |
|---|---|---|---|---|
| `sanguo-general-still` | 三国虎将 · 大师静帧 | `still` | hd2d / hero | 三国重甲虎将的大师静帧：玄铁鱼鳞甲、暗金兽面吞肩、猩红披风与长剑铜虎符，烽火冷月对撞的戏剧侧光，方形单图、纯色抠像底，适合三国题材主角或 BOSS。 |
| `sanguo-battle-map` | 三国攻城战场 · 场景 | `map` | hd2d / standard | 黄昏三国攻城战场的横版场景底图：夯土城墙、箭楼、半开城门、护城河与成片营帐，落日逆光与烽火烟尘拉出厚重空气透视，适合关卡背景或战场底图。 |

### 志怪/山海（3）

| ID | 名称 | 用途 | 方向 / 档位 | 说明 |
|---|---|---|---|---|
| `zhiguai-beast-sheet` | 山海异兽 · 威吓待机帧表 | `sheet` | hd2d / standard | 山海经风格异兽的六帧待机与威吓循环：伏卧、抬头、低吼、撑地、威吓、伏回，蹄下青碧灵火同格表现，适合地图生物、宠物或 BOSS 待机。 |
| `zhiguai-spirit-portrait` | 志怪狐灵 · 角色立绘 | `portrait` | hd2d / standard | 志怪风狐族琴师半身立绘：月白墨青衣衫、银发狐耳、三条墨青狐尾与焦尾古琴，冷月与萤火营造清冷幽微气质，适合角色对话、图鉴或卡面底图。 |
| `zhiguai-mountain-map` | 山海秘境 · 荒山古刹场景 | `map` | hd2d / standard | 山海秘境中的荒山古刹横版场景：悬崖、苔藓飞檐、蜿蜒石阶、幽青石灯与云海巨兽脊背，云隙淡金天光点亮屋脊，适合秘境关卡、探索场景或剧情过渡。 |

### 赛博国潮（3）

| ID | 名称 | 用途 | 方向 / 档位 | 说明 |
|---|---|---|---|---|
| `cyber-guochao-hero-still` | 赛博国潮 · 霓虹行者大师静帧 | `still` | hd2d / hero | 赛博国潮霓虹行者的大师静帧：盘扣短褂、霓虹灯带、全息面罩与电子步摇，青蓝与朱红霓虹撞色，方形单图、纯色抠像底，适合科幻国风主角或标题主视觉。 |
| `cyber-guochao-street-map` | 赛博国潮 · 不夜坊市场景 | `map` | hd2d / standard | 雨夜赛博国潮坊市的横版场景：飞檐楼阁挂满霓虹灯牌、全息锦鲤游过街心、朱红灯笼与青蓝霓虹对撞、积水倒映灯火，三层纵深与清晰主通道，招牌只用抽象符号不构成文字。 |
| `cyber-guochao-talisman-sheet` | 赛博国潮 · 霓虹符箓特效帧表 | `sheet` | pixel / draft | 赛博国潮霓虹符箓的四帧像素特效：符箓显现、能量汇聚、符阵展开、爆发消散，青蓝全息符纸配朱红符纹与鎏金回纹，全部用不透明像素色块表现发光。 |

### 田园/经营（2）

| ID | 名称 | 用途 | 方向 / 档位 | 说明 |
|---|---|---|---|---|
| `tianyuan-farm-map` | 田园经营 · 阡陌村舍场景 | `map` | pixel / standard | 像素风江南田园经营地图：四分之三俯视下的青瓦农舍、柿子树、菜畦稻田、小溪石桥与竹林山坡，暖金晨光与有限暖调色板，适合家园、种田与经营玩法底图。 |
| `tianyuan-villager-still` | 田园小掌柜 · Q 版大师静帧 | `still` | chibi / draft | Q 版二头身田园小掌柜大师静帧：竹斗笠、杏黄短袄、青绿围裙、木算盘与一筐柿子，暖阳下挥手招呼，方形单图、纯色抠像底，适合经营游戏 NPC 或放置卡牌小人。 |

### 放置卡牌（3）

| ID | 名称 | 用途 | 方向 / 档位 | 说明 |
|---|---|---|---|---|
| `card-hero-portrait` | 放置卡牌 · SSR 谋士卡面 | `portrait` | hd2d / hero | 放置卡牌 SSR 谋士的竖版卡面：月白墨青鹤氅、鎏金羽扇与青玉令牌，晨曦云海与白鹤作背景，上方与侧边预留卡面 UI 空白但不画卡框与文字，适合抽卡展示、图鉴与英雄详情页。 |
| `card-skill-fx-sheet` | 放置卡牌 · 技能爆发特效帧表 | `sheet` | pixel / draft | 放置卡牌技能爆发的四帧像素特效：聚能、蓄势、爆发、消散，鎏金古钱居中、青碧莲瓣火焰与朱红回纹环绕、金色气浪上冲，适合卡牌技能释放或图标动效。 |
| `card-chibi-idle-video` | 放置卡牌 · Q 版待机循环运动 brief | `video` | chibi / draft | 放置卡牌 Q 版角色的图生视频运动 brief（约 2.4 秒无缝待机循环）：锁定镜头与根位置，只让呼吸、呆毛、挂饰与衣角动起来，强调保持原图画风、配色与纯洋红背景。 |

### 4.1 修仙 / 武侠动作帧表速查

以下 12 个动作是本库按修仙（御剑飞行、打坐吐纳、结印施法、渡劫、炼丹、御符）与武侠（拔剑、收剑、轻功、出掌、舞剑、受伤）动作清单逐一编写的 `sheet` 模板；网格与 `sizeHints.grid` 一致，`actionHints` 条数等于网格格数，逐帧细节写在提示词正文的"逐帧设计/帧表约束"里。

| 题材 | 动作 / 技能 | 模板 ID | 网格（帧数） | 建议尺寸 | 逐帧阶段（`actionHints` 摘要） |
|---|---|---|---|---|---|
| 修仙/仙侠 | 御剑飞行 | `xianxia-yujian-flight` | 2x3（6 帧） | 1536x1024 | 蓄势 → 起剑 → 升空 → 疾行 → 回转 → 收势 |
| 修仙/仙侠 | 打坐吐纳 | `xianxia-meditation` | 2x2（4 帧） | 1024x1024 | 静坐 → 纳气 → 聚息 → 吐气 |
| 修仙/仙侠 | 结印施法 | `xianxia-hand-seal` | 2x3（6 帧） | 1536x1024 | 起势 → 合掌 → 结印 → 蓄灵 → 施放 → 收势 |
| 修仙/仙侠 | 渡劫 | `xianxia-tribulation` | 2x4（8 帧） | 1774x887 | 凝神 → 警觉 → 承雷 → 光裂 → 硬抗 → 蓄势 → 破境 → 飞升 |
| 修仙/仙侠 | 炼丹 | `xianxia-alchemy` | 2x2（4 帧） | 1024x1024 | 生火 → 控火 → 开炉 → 丹成 |
| 修仙/仙侠 | 御符 | `xianxia-talisman` | 2x2（4 帧） | 1024x1024 | 取符 → 诵诀 → 掷符 → 成阵 |
| 武侠/江湖 | 拔剑 | `wuxia-draw-sword` | 2x2（4 帧） | 1024x1024 | 按剑 → 顶鞘 → 出鞘 → 定势 |
| 武侠/江湖 | 收剑 | `wuxia-sheath-sword` | 2x2（4 帧） | 1024x1024 | 反手 → 对鞘 → 归鞘 → 按剑 |
| 武侠/江湖 | 轻功 | `wuxia-qinggong` | 2x3（6 帧） | 1536x1024 | 蓄力 → 起跳 → 腾空 → 踏风 → 翻身 → 落地 |
| 武侠/江湖 | 出掌 | `wuxia-palm-strike` | 2x2（4 帧） | 1024x1024 | 蓄力 → 转腰 → 推掌 → 收势 |
| 武侠/江湖 | 舞剑 | `wuxia-sword-dance` | 2x4（8 帧） | 1774x887 | 起势 → 挽花一 → 挽花二 → 弓步平斩 → 回身撩剑 → 腾步点剑 → 收剑立势 → 吐纳定势 |
| 武侠/江湖 | 受伤 | `wuxia-hurt` | 2x2（4 帧） | 1024x1024 | 受击 → 踉跄 → 稳身 → 喘息 |

> 这些动作帧表适合技能前摇、图标/演出参考、特效与生物的逐帧；**主角关键动作更稳的路线是"主图 → 图生视频 → 回装"**，见第 7.2 节。

## 5. 占位符参考

| 占位符 | 名称 | 是否推荐覆盖 | 说明 |
|---|---|---|---|
| `{subject}` | 主体 | 推荐覆盖 | 主体的一句话身份/地点：角色、异兽、特效或场景。 |
| `{action}` | 动作/状态 | 推荐覆盖 | 动作、技能或场景状态名；帧表模板的逐帧设计写在提示词正文的「逐帧设计」里，改动动作名不会自动改写逐帧设计。 |
| `{style}` | 画风总纲 | 可选覆盖 | 画风描述。默认取模板 direction 对应的仓内风格行（HD-2D / 16-bit 像素 / Q 版），带 seed 时可在厚涂、工笔、三头身等备选中切换。 |
| `{palette}` | 配色（文字） | 可选覆盖 | 用文字命名的主色、点缀色与明暗约束；不给十六进制色表与颜色数上限，限色色板由 palette_tool 在出图后构建。 |
| `{camera}` | 机位/构图 | 可选覆盖 | 视角、机位高低、人物位置、朝向与安全边距；帧表模板强调每格同一机位与比例。 |
| `{lighting}` | 光照/气氛 | 可选覆盖 | 主光方向、色温、轮廓光与明暗对比。 |
| `{details}` | 服饰/道具/材质 | 可选覆盖 | 服饰层次、随身道具、材质与纹样；纹样与符纹只作抽象符号，不构成可读文字。 |
| `{background}` | 背景处理 | 可选覆盖 | 背景策略：角色帧表/静帧/特效/图生视频用纯色抠像底（默认纯洋红 #FF00FF，含紫红设计时改纯绿 #00FF00 或纯蓝 #0000FF）；立绘/卡面用完整绘制的背景；场景底图不使用本占位符。 |
| `{aspect}` | 画幅 | 可选覆盖 | 画幅描述，默认由模板 sizeHints.aspect 派生（如「3:2 横版」）。建议保留默认，以与网格和宿主比例一致。 |
| `{negative}` | 负面约束 | 可选覆盖 | 完整的中文负面约束句（「画面中不得出现：…。」）。提示词末尾以可选占位符 {negative?} 整段嵌入；传 --set negative= 可去掉整段；模板的 negative 字段即其默认值，negativeEn 是英文负向词。 |

**覆盖规则**

- 每个模板的 `placeholders` 是它实际用到的占位符白名单（顺序固定，`negative` 最后）；`defaults` 是默认值，`variants` 是 `--seed` 备选。`show <id>` 可看全部默认值，`show <id> --format json` 可看完整 `variants`。
- 覆盖方式：`--set name=value`（可重复）或快捷参数 `--subject`、`--action`、`--style`、`--palette`、`--camera`、`--lighting`、`--details`、`--background`、`--negative`；同一个占位符同时出现时快捷参数优先于 `--set`。值会去掉首尾空白，**不能包含 `{` 或 `}`**；除 `negative` 外不能为空。
- 未指定的占位符回退到模板默认值；`--seed` 只作用于未被覆盖且带 `variants` 的占位符。
- `{negative?}` 是可选占位符：默认把模板的 `negative` 整句嵌入提示词末尾；`--set negative=` 或 `--negative ""` 会整段去掉（末尾只剩句号），适合模型有独立 Negative 输入框时只填负面词。`--format text` 的"负面提示词"行此时显示 `（已省略）`。
- `background`：除 `map` 模板（9 个占位符，不含 `background`）外，其余模板都声明 `background`。帧表/静帧/特效/视频默认纯洋红 `#FF00FF` 抠像底并写明后期透明通道；立绘/卡面为完整绘制的背景。需要换键色时覆盖它，例如 `--background "纯绿 #00FF00 纯色背景，人物以外全部为纯绿，无地面、无投影、无光晕；后期抠像为透明通道"`；值里不要写 `{subject}` 之类的占位符。
- `aspect`：默认由 `sizeHints.aspect` 派生（如 `3:2 横版`、`1:1 方形`）。覆盖它只改提示词措辞，不改 `sizeHints` 里的建议尺寸；为保持网格与宿主画幅一致，一般保留默认。
- `action`：动作/状态名。帧表的逐帧分解写在提示词正文，`actionHints` 是它的结构化摘要；**只改 `action` 名字不会自动重写逐帧分解**。要换动作，请同时手动编辑渲染结果里的逐帧段，或新增模板。
- `negative` / `negativeEn`：提示词末尾内嵌中文负面句（"画面中不得出现：…。"）；`negative` 字段是同一句中文负面约束，`negativeEn` 是英文负面词表。给带独立 Negative 栏的模型时从 `--format json` 分取 `prompt`、`negative`、`negativeEn`。
- `palette` 与 `paletteHint`：`{palette}` 是写进提示词的颜色词（不给色表与色数上限）；`paletteHint` 是给 `palette_tool.py` 的配色意图（主色、描边色、建议色数），不自动进入提示词。
- `style`：默认取 `direction` 对应的仓内风格行；`--style` 可整体替换（例如换成 hibit 扁平无描线风格，或模型偏好的画风描述）。

## 6. `--seed` 与确定性变体

- **不传 `--seed`**：所有占位符取默认值，输出完全确定（`variantIndex` 全为 `0`，被覆盖项为 `null`）。
- **传 `--seed N`**：对每个未被覆盖且带 `variants` 的占位符，在 `[默认值] + variants` 里确定性选一个：`sha256("N|模板id|占位符")` 取前 8 字节对选项数取模。同一 seed、同一模板、同一占位符在任何机器、任何次数下结果一致。
- 哪些占位符会随 seed 变：所有模板的 `style`、`palette`、`camera`、`lighting`，以及 `guofeng-dialogue-portrait`、`zhiguai-spirit-portrait`、`card-chibi-idle-video` 三个模板的 `background`。`subject`、`action`、`details`、`aspect`、`negative` 不参与。
- `render --format json` 的 `variantIndex` 告诉你每个占位符选了哪一项（`0` = 模板默认，`k` = 第 k 个备选），`values` 是最终填入的全部值；`show <id> --format json` 的 `variants` 是完整备选列表。
- 覆盖了全部变动占位符后，任意 seed 的输出相同（测试验证）；`--seed 0` 也参与哈希选择，所以"不传 seed"与"`--seed 0`"不保证相同。
- 测试对全部 30 个模板在 seed 0–39 上验证：每个带备选的占位符的每个下标都可达，且每个模板至少产生 17 种不同渲染结果。
- 用法：`--seed 7` 适合快速换一套配色/机位；想做多版候选，用不同 seed 各渲染一次，或把 `--format json` 里的 `variantIndex` 记进你的出图记录。

## 7. 和生成流程怎么配合（手动接入）

本库**不自动接入任何脚本**。`render` 只把提示词写到 stdout 或 `--output` 文件；下一步由你（或 Agent）把文本交给生成入口。下面是与仓内流程衔接的建议方式。

### 7.1 通用图像：`route_media.py` 或宿主自带图像工具

1. **渲染并落盘**：`render <id> --seed N --output run/prompt.txt`（如需多版，换 seed 与输出名）。
2. **（可选，帧表/动作）出构图引导**：`plan_guide.py --frames 6 --rows 2 --cols 3 --cycle run --output-dir <plan>`（一次性技能用 `--cycle none`；`--rows/--cols` 取自模板 `sizeHints.grid`，`--frames` 是格数，如 2×3 传 6、2×4 传 8）。引导图与提示词都在 `<plan>` 中，把 `guide.png` 作为参考图附上；固定比例/脚底线的需求可用 `make_anchor_layout.py`，空白安全格用 `make_layout_guide.py`。
3. **生成**：走媒体路由时，把渲染结果写到 prompt 文件后调用
   `python "<skill-dir>/../generate2dmedia/scripts/route_media.py" image --prompt-file run/prompt.txt --size 1536x1024 --out-dir <take>`；需要参考图时加 `--reference <png>`（参考顺序见 [master-still.md](master-still.md)）。`--size` 用模板 `sizeHints.suggested`（如 1536x1024、1024x1024、1672x941），帧表网格的 `--rows/--cols` 以 `sizeHints.grid` 为准。宿主自带图像工具（Codex 的 `image_gen`、Antigravity 等）时，把 `render` 的文本粘贴进工具，尺寸用 `sizeHints.suggested`，有引导图就一并附上。路由与计费细节见 [generate2dmedia](../../generate2dmedia/SKILL.md)。
4. **帧表后处理**：`sheet_qc.py spill --input <sheet> --rows R --cols C --output-dir <new>` → `generate2dsprite.py process --input <sheet> --target asset --mode <mode> --rows R --cols C --output-dir <new> --strict-qc` → `sheet_qc.py frames ...` → `scale_frames.py` → `build_animation_clips.py` → `export_engine.py`。参数与逐项含义见 [SKILL.md](../SKILL.md)、[processing.md](processing.md)、[frames-and-clips.md](frames-and-clips.md)。
5. **看片与 QC**：文字水印、手部/武器、飘带越格、比例漂移都不是提示词能保证的；按 `sheet_qc.py`、`animation-review` 的流程检查，不合格就换 seed/改占位符/重出。

### 7.2 角色：先主图，再动作

- `still` 模板（`xianxia-master-still`、`wuxia-master-still`、`sanguo-general-still`、`cyber-guochao-hero-still`、`tianyuan-villager-still`）输出 1:1 单角色全身主图，是角色身份母版；`portrait` 用于对话立绘/图鉴/卡面；`map` 用于场景底图。
- 角色动作的推荐路线不是直接出动作帧表，而是：主图 → `master_still.py`（`generate --takes 3`、`approve` 等）→ `video2dsprite` 的 `prepare_i2v_input.py prepare --master <master.png> --action <动作> --facing right --output-dir <job>` 与 `route_media.py video` → 抽帧回装。详见 [master-still.md](master-still.md)、[video-handoff.md](video-handoff.md)、[battle-figures.md](battle-figures.md)。
- `master_still.py` 会构造自己锁身份、锁画风的提示词，**不会自动读取本库**。用宿主图像工具单独出主图时，可直接粘贴 `still` 模板的渲染结果；走 `master_still.py` 时，可把本库模板当作主体/画风/配色词的素材来源，把身份、姿态与配色词分别落到它的 `--spec`、`--subject`、`--identity`、`--pose`、`--extra` 等入口（以 `master_still.py --help` 与 [master-still.md](master-still.md) 为准），不要指望它直接消费 `render` 的输出。
- `sheet` 里的动作模板（御剑飞行、拔剑等）适合技能前摇、图标/演出参考、特效与生物的逐帧；主角关键动作优先走上面的视频路线，身份一致性与动作质量更稳。
- `video` 模板 `card-chibi-idle-video` 是图生视频的中文运动 brief：先按 `tianyuan-villager-still` 或同题材 `still` 出 1:1 主图，再用该 brief 让角色做待机呼吸循环；宿主视频模型吃中文就直接粘贴，走原生 `video2dsprite` 时按 [video-handoff.md](video-handoff.md) 的规则改写或翻译。

### 7.3 场景、立绘、卡面与配色后处理

- `map` 模板只出场景美术底图（16:9 横版 1672x941，或 1:1 俯视 1024x1024）；可玩地图的碰撞、出口、路线与地块数据由 [generate2dmap](../../generate2dmap/SKILL.md) 的 `map_bundle` 另做。
- `portrait` 模板已按 3:4 卡面或 1:1 半身立绘预留 UI 空白，但不画卡框、标题、数值与文字；这些由 UI 层叠加（`card-hero-portrait`、`guofeng-dialogue-portrait`、`zhiguai-spirit-portrait`）。
- `paletteHint` 记录了配色意图（主色、描边色、建议色数），出图后可交给 `palette_tool.py` 建色板、锁色或做变体；像素化走 `pixel_reduce.py` / `pixel_look.py`。提示词正文的 `{palette}` 只写颜色词，不写十六进制色表（键色 #FF00FF / #00FF00 除外）。细节见 [palette-and-pixels.md](palette-and-pixels.md)、[pixel-looks.md](pixel-looks.md)。

## 8. 如何新增或修改模板

1. 编辑 [zh-templates.json](zh-templates.json) 的 `templates`，或先 `cp` 一份用 `--data <副本>` 试验（`--data` 可放在子命令前或后）。修改前先看 `show <id> --format json` 的结构。
2. 必填字段：`id`（小写 kebab-case，唯一）、`name`、`genre`（与 `genreId` 对应）、`genreId`、`use`、`category`、`tier`、`direction`、`description`、`prompt`、`negative`、`negativeEn`、`paletteHint`、`camera`、`actionHints`、`sizeHints`（`aspect`、`suggested`，帧表加 `grid`，可带 `note`）、`tags`、`placeholders`、`defaults`、`variants`。
3. `placeholders` 必须覆盖 `prompt` 中出现的全部 `{name}` / `{name?}`，且每个声明的占位符都要在 `prompt` 里出现（不允许只声明不使用）；`negative` 放最后。`defaults` 给每个占位符非空默认值（仅 `negative` 可为空，配合 `{negative?}`）。
4. `prompt` 以 `{negative?}` 结尾，并包含 `{aspect}的`（如"生成一张 {aspect}的 2D 游戏……"）；纯文本里不要出现其他花括号，也不要在提示词里点名具体作品、IP、在世艺术家或画师。
5. `variants` 至少为 `style`、`palette`、`camera`、`lighting` 各提供一个与默认不同的备选（`background` 可选）；备选不得与默认重复或为空。新增占位符不需要改脚本即可用 `--set` 覆盖；要专用快捷参数，把它加进脚本的 `OVERRIDE_FLAGS` 和 `placeholderDocs`。
6. `sheet` 模板：`sizeHints.grid` 写 `行x列`，`actionHints` 条数必须等于格数；提示词写明阅读顺序、每格同一角色/比例/机位、约 15% 安全边距、不越格、不画格线/边框/序号；特效帧表提示光效为不透明实色色块并说明人物层与特效层分开生成/抠像对齐。
7. `still`/`portrait`/`video`：角色类用纯色键控底并写"后期抠像为透明通道"，卡面/立绘用完整绘制背景并明确"不画卡框/文字/数值"；`map` 不用 `background` 占位符，写"铺满画幅、不留白边、不留透明区域"。
8. 内容红线（与 [prompt-rules.md](prompt-rules.md) 一致）：不把十六进制色表、色数上限、逻辑像素网格或"透明通道/PNG"直接写进提示词（键色 #FF00FF / #00FF00 与"后期抠像"说明除外）；负面词要含文字/水印/边框/多余肢体/模糊等本仓常见项；`negativeEn` 用英文关键词表、逗号分隔（`UI`、`3D` 等缩写保留大写，不含中文）。`paletteHint` 可以写建议色数、描边色与 hex 参考，但那是给色板/后处理步骤的。
9. 如果新增题材/用途/档位/方向，要同时更新 JSON 的 `genres`/`uses`/`tiers`/`directions` 表（带中文名、别名、说明）与 `placeholderDocs`；本文件第 3、4、5 节的表可用脚本从 JSON 重新生成或手动同步（测试会检查每个模板的 id 与名称都出现在本文件中）。
10. 自检：在仓库根目录运行 `python -m pytest -q tests/test_zh_templates.py`。测试会校验 schema、id 唯一、占位符声明与可渲染、题材/用途/动作清单门槛、seed 确定性与变体覆盖、CLI 各格式与退出码、本文件的索引覆盖与链接有效性。

## 9. 中文模型、英文模型与提示词长度

- **中文模型**（即梦、可灵、通义万相、文心一格、Qwen-Image、Seedream 等）：直接粘贴 `render` 的文本（`--format text` 或 `--format markdown` 的提示词块）。有的模型分"正向提示词 / 负面提示词/不希望出现"两个输入框：从 `render --format json` 取 `prompt` 与 `negative`（英文界面用 `negativeEn`），或复制 text 输出的"负面提示词"行。单输入框直接粘贴整段——正文末尾已内嵌"画面中不得出现：…"。
- **英文模型**：用 `render --format json` 取 `prompt`、`negativeEn`，把正向提示词翻译成英文后用同一套结构（网格、安全边距、纯色键控底、负面约束）；不要丢掉"no text/watermark"等负面词。
- **长度**：渲染后的中文提示词约 650–1250 字，中位数约 980 字（`render --format json` 可看 `prompt` 长度；`xianxia-tribulation` 最长，约 1200 字）。若宿主模型有长度上限，优先保留任务/网格/主体身份/背景/负面句，用 `--style`、`--palette`、`--camera`、`--lighting`、`--details` 覆盖成更短的短语来压缩。
- **透明背景**：不同模型对"透明通道"的理解不稳定，所以角色类模板统一写纯洋红 `#FF00FF` 纯色底 + "后期抠像为透明通道"；真正的 alpha 来自 `generate2dsprite.py process` / `sheet_qc.py` 的实测抠像，而不是模型直接输出透明 PNG。角色含紫红设计时用 `--background` 或 `background` 变体换成纯绿 `#00FF00`（个别模板有纯蓝备选）。
- **像素方向**：模板只描述 16-bit 像素画风，像素颗粒/限色/去抗锯齿由后处理完成（[pixel-looks.md](pixel-looks.md)、[palette-and-pixels.md](palette-and-pixels.md)）。
- **负面词不是质检**：模型常忽略部分负面词；文字、水印、多余手指、武器穿格、飘带越界仍需看片与 QC。

## 10. 已知限制

- 仅提示词文本工具：不生成图/视频、不保证画质与角色一致性、不自动接入任何脚本或资产目录。
- `video` 用途目前只有 1 个模板（`card-chibi-idle-video`，Q 版待机循环）；御剑、轻功等动作视频请把对应 `sheet`/`still` 的动作描述改写成运动 brief，或按 [video-handoff.md](video-handoff.md) 写原生提示词。
- 动作帧表以 `sheet` 为最终交付；主角关键动作的质量上限不如"主图 → i2v → 回装"路线，优先走 `video2dsprite`。
- 不包含 hibit 扁平无描线方向的默认模板；需要时用 `--style` 覆盖画风行（规则见 [hibit.md](hibit.md)）。
- `map` 只出美术底图，不含碰撞、传送点、路线或可玩数据。
- `--seed` 只在备选里做确定性选择，不做随机采样、不做批量抽卡；不传 seed 没有变化。
- 模板不针对具体 IP、真人、在世艺术家或受版权保护的角色；`--set subject=...` 若填入此类内容，请自行确认授权与合规。
- 提示词以中文为主；对中文理解弱的模型，请翻译后使用并保留结构化约束。

## 11. 文件与自检

| 文件 | 作用 |
| --- | --- |
| [zh-templates.json](zh-templates.json) | 机器可读模板库：schemaVersion、题材/用途/档位/方向表、占位符说明、30 个模板（默认值与变体） |
| [zh_templates.py](../scripts/zh_templates.py) | 仅标准库的命令行：`list` / `show` / `render` / `genres` |
| 本文件 | 中文使用说明、索引与接入指南 |
| `tests/test_zh_templates.py` | 数据、CLI、seed、文档索引与链接的自动化校验 |

```powershell
# 在仓库根目录自检（模板库、CLI、文档链接）
python -m pytest -q tests/test_zh_templates.py
```

也建议顺带跑仓内既有回归：`tests/test_cli_encoding.py`（新脚本在 cp1252/cp950 下 `--help` 必须退出 0 且输出 ASCII——本脚本已满足）、`tests/test_skill_packages.py`（Markdown 本地链接检查）。
