# 考研英语一历年真题（2001–2024）结构化精研与双端输出方案设计

- **日期**：2026-12-24
- **状态**：待用户最终审阅确认（Builder Check Completed）
- **定位**：项目级设计（数据规范 + 会话内视觉精读建库流程 + 校验门禁 + `.docx` / 离线 `.html` 双端编译管线；**首轮实施计划聚焦阶段 0 + 阶段 1 双样板，确认满意后再开批剩余 22 套**）

---

## 1. 意图与背景（Intent & Why）

用户正在准备考研英语一，希望将工作区中 **2001–2024 年全部 24 套真题** 系统整理成易于学习的资料，核心聚焦两件事：
1. **复杂语法**：把长难句的主干与修饰层级拆透，并把典型语法现象（如表语前置全部倒装、嵌套定语从句、非谓语作状语、虚拟语气、特殊句型等）沉淀成可复用的专题卡，配有公式、规则、对比表、口诀与小练习。
2. **重难点词汇**：在真实语境中突出熟词僻义、固定搭配、近义易混词、核心高频词与写作亮点词伙，并与用户现有词汇基础打通（标记哪些已在已有词库中、哪些是真题新增）。

用户已明确要求：**全卷全解析**、采用 **模块化 JSON 源数据 + 视觉精读分批建库 + 双端编译管线**，输出 **Word `.docx` 文档** 与 **独立单文件离线 HTML 交互页**。

---

## 2. 目标、非目标与反目标（Goals / Non-Goals / Anti-Goals）

### 目标（Goals）
- 覆盖 `真题/` 目录下 **2001–2024 年全部 24 套考研英语一真题**（兼容 2001–2004 旧题型与 2005–2024 现行题型）。
- 每套实现**全卷全解析**：完形填空、阅读 Part A（4 篇）、新题型 Part B（如适用）、翻译 Part C（或旧版 Part B）、写作 Part A/B（如适用），以及客观题逐题定位与干扰项剖析、完形四选一辨析、写作原图+原创范文+高分句型与词伙。
- 建立跨年份共享的**语法专题库**（延续 [2004.docx](file:///c:/Users/jiuhe/Desktop/English/material/2004.docx) 的清晰教学风格），所有真题长难句通过 `grammar_tags` 双向挂载，自动反向聚合历年例句。
- 与现有 [words.json](file:///c:/Users/jiuhe/Desktop/English/english_review/assets/data/words.json)（2,648 个核心词及派生词）做**只读自动比对**，在词汇表中清晰区分「已在基础词库」与「真题新增重难点」，并统计跨年份出现频次。
- 通过自动化校验门禁确保原文干净、题号完整、答案与末页速查一致、引用不悬空。
- 由同一份 JSON 源数据一键编译出：
  - **打印/精读端**：单年 `YYYY_英语一全卷精析.docx` + 跨年 `历年语法专题汇总.docx` + `历年高频重难点词汇汇总.docx`。
  - **交互学习端**：零依赖单文件离线 `YYYY_英语一交互精读.html` + 跨年导航与检索总入口 `index.html`。
- 完整吸收并校对升级用户已有笔记 [2004.docx](file:///c:/Users/jiuhe/Desktop/English/material/2004.docx) 中的优质精译、词义辨析和语法专题。

### 非目标（Non-Goals）
- 本阶段**不修改**现有 [english_review](file:///c:/Users/jiuhe/Desktop/English/english_review) Flutter 应用（仅只读其 `assets/data/words.json` 作词库比对参考；后续若需接入 App，可直接消费 `exams/data/*.json`）。
- 不处理听力音频或听力题目（当前 PDF 集合中不含音频文件；若 2002–2004 PDF 含有听力题文字，仅做是否存在的盘点记录，不强行编造音频）。
- 不构建联网后端、账号系统、云端同步或在线词典 API。
- 不删除或移动用户原有的 `真题/` 重复文件夹或 `material/2004.docx`。

### 反目标（Anti-Goals — 即使程序跑通也算失败）
- 出现明显机翻腔的中文译文、空洞模板化的语法套话（例如每句只写“主谓宾+状语从句”而不拆解真实难点）。
- 原文存在 OCR 乱码、完形空格编号错位、翻译下划线范围丢失、页眉/水印污染（如“南山小菊花”“绝密★启用前”），或标准答案与试卷末页速查不一致。
- 写作题丢失漫画、柱状图、表格等原图信息（如 2024 年 Part B 的漫画+柱状图、2001 年的漫画）。
- 把 2001–2004 年旧题型硬套进 2005–2024 年的 52 题结构。
- 生成的 `.html` 依赖外部 CDN、在线字体或同目录外部资源文件（导致双击离线打开时样式或图片失效）。

---

## 3. 工作区现状与硬约束（Constraints）

已核实的工作区事实：
- **唯一权威真题源**：[真题及答案速查（2001-2024）](file:///c:/Users/jiuhe/Desktop/English/真题/真题及答案速查（2001-2024）)（24 份 PDF，总计 **380 页**）。另一目录 [（2001-2024）英语一（2025）/真题及答案速查（2001-2024）](file:///c:/Users/jiuhe/Desktop/English/真题/（2001-2024）英语一（2025）/真题及答案速查（2001-2024）) 经文件名与字节大小比对完全重复，`真题解析及复习思路（2001-2024）` 为空。
- **全部为纯扫描图片 PDF**：抽查 2001、2004、2010、2015、2020、2024 共 6 份，`pdftotext` 提取文本均为 0 字符；不含现成解析文字版；部分 PDF 含双面扫描空白页（如 2001 年第 2 页）。
- **历年题型与页数存在历史差异**（实测 `pdfinfo` 与逐套抽查首尾页）：
  - `2001`（16 页）、`2002`（14 页）、`2003`（15 页）：**三份 PDF 末页均停在 `Section III Writing #46`，均无参考答案页与官方翻译参考译文**；第 3 页均直接是 `Section I Use of English`（1–20），不含听力文字；旧版翻译 `Part B` 为 41–45，且各年分值略有差异（如 2001 年翻译 15 分、2002 年 10 分），**无新题型、无小作文**。
  - `2004`（15 页）：第 15 页含参考答案；`Section I` 完形（1–20）、`Section II Part A` 阅读（21–40）、`Part B` 翻译（41–45）、`Section III Writing`（46），**无新题型、无小作文**。
  - `2005–2024`（均 16 页）：标准 52 题结构——完形（1–20）、阅读 A（21–40）、新题型 B（41–45）、翻译 C（46–50）、写作 A（51）、写作 B（52），末页含客观题答案及翻译参考译文（写作仅标注“见分析”）。
- **既有资产**：
  - [2004.docx](file:///c:/Users/jiuhe/Desktop/English/material/2004.docx)（148 段）：含 2004 完形精译与搭配辨析、“表语前置全部倒装”专项语法卡（含公式、规则、对比表、口诀、练习判断、原句复盘）及部分阅读精译，存在个别笔误（如 `oneparent`、`twoworkingparent` 等）需在迁移时校对修正。
  - [words.json](file:///c:/Users/jiuhe/Desktop/English/english_review/assets/data/words.json)：2,648 条核心词（字段：`id`, `list`, `day`, `word`, `pos`, `meaning`, `derivatives`）。
- **本机环境**：Python 3.14.5（基础环境尚未安装 `python-docx`/`lxml`/`Pillow`/`PyMuPDF`/`jinja2`），`node` 与 `npm 11.20.0` 已安装，`pdftoppm`（TeX Live 2026）和 `pandoc`（Anaconda）可用；无 `tesseract`、`uv`、`libreoffice`；工作区根目录无 `.git`。

---

## 4. 已评估方案与选型（Approaches）

| 方案 | 做法 | 优点 | 代价 / 缺陷 | 结论 |
|---|---|---|---|---|
| **方案 A：模块化 JSON 源数据 + 视觉精读分批建库 + 双端编译管线** | 独立 `exams/` 目录沉淀每套结构化 JSON 与共享语法专题库；`pdftoppm` 切图后逐页视觉精读转录并裁剪配图；校验脚本守门；同一源数据编译 `.docx` 与单文件离线 `.html` | 数据最干净、零 OCR 脏乱；支持复杂语法分层高亮与跨年统计聚合；双端同步更新零返工；未来可无缝接回 `english_review` 或 Anki | 前期需搭建 Schema、校验与双端渲染器；24 套全卷精析需分批推进 | **已选（用户确认）** |
| **方案 B：Markdown 手写精读稿 + `pandoc` 转换** | 每套手写 Markdown 标注稿，用 `pandoc` 转 `.docx` 和 `.html` | 初期脚本省事、源码纯文本易改 | 难以支撑 HTML 句法高亮切换、点词悬浮卡、自测隐藏答案、跨 24 年词频统计与 `words.json` 自动去重 | 放弃 |
| **方案 C：本地批量 OCR 铺底 + 轻量机翻/模板** | 安装 OCR 批量扫完 380 页生成粗文本，再用脚本切题并填充机翻/模板解析 | 骨架铺开速度最快 | 与“全卷全解析 + 复杂语法重点”严重冲突，空格编号/下划线/漫画图表易大面积出错或丢失，返工成本极高 | 放弃 |

---

## 5. 目录与架构设计（Directory Layout）

所有新增工程文件集中在 `c:\Users\jiuhe\Desktop\English\exams\` 下，不污染原有目录：

```text
exams/
├── schema/
│   ├── exam.schema.json            # 单套真题 JSON Schema
│   ├── grammar_bank.schema.json    # 跨年份语法专题库 Schema
│   └── vocab_index.schema.json     # 跨年份汇总词库 Schema（生成产物）
├── grammar_bank.json               # 跨年份共享语法专题库（手工精编，随批次扩充）
├── data/
│   └── YYYY.json                   # 2001.json ~ 2024.json，每套独立源数据
├── assets/
│   └── YYYY/                       # 写作漫画、柱状图、表格等裁剪原图（PNG）
├── raw_pages/
│   └── YYYY/                       # pdftoppm 切图缓存（仅建库/校对用，不进入交付产物）
├── tools/
│   ├── render_pages.py             # PDF -> 高清 PNG + 跳过纯白页 + 生成页清单
│   ├── validate.py                 # Schema、题号、答案一致性、引用完整性与水印清洗校验
│   ├── build_vocab_index.py        # 聚合 24 套词汇 + 与 words.json 自动匹配去重/计频
│   ├── build_docx.js (or .py)      # 编译单年 .docx + 跨年语法/词汇总册 .docx
│   └── build_html.py               # 编译零依赖单文件离线 .html + 总入口 index.html
└── output/
    ├── docx/
    │   ├── YYYY_英语一全卷精析.docx
    │   ├── 历年语法专题汇总.docx
    │   └── 历年高频重难点词汇汇总.docx
    └── html/
        ├── YYYY_英语一交互精读.html
        └── index.html
```

---

## 6. 核心数据模型设计（Data Schema）

### 6.1 单套真题 `exams/data/YYYY.json`
顶层采用**弹性 `sections` 数组**，不写死 52 题：

- **元信息**：
  - `year`（整数，如 `2024`）
  - `title`（如 `"2024年全国硕士研究生招生考试英语（一）试题"`）
  - `format_era`：`"legacy_2001_2004"` 或 `"modern_2005_2024"`
  - `source_pdf`（相对路径，指向唯一权威目录 PDF）
  - `page_count`、`answer_source`（`"pdf"` / `"external_verified"` / `"missing_in_pdf"`）、`answer_reference_note`（当为 `"external_verified"` 时记录权威口径来源说明或链接，便于复核）
  - `answer_summary`（扁平键值表 `question_no -> answer`，便于快速核对与渲染卷首速查表；缺失时允许 `null`）
  - `status`（`"draft"` / `"reviewed"` / `"published"`）
  - `sections`：数组，每个 section 含 `id`、`section_label`（如 `"Section II Part A · Text 1"`）、`type`（枚举：`cloze` | `reading_a` | `reading_b_new_type` | `translation` | `writing_a` | `writing_b` | `other`）、`points`（可选整数，兼容 2001–2004 历史分值差异）、`directions`、`title`、`paragraphs`、`questions`、`translation_items`、`writing_task`。

### 6.2 段落与句子级（核心学习单元）
每篇文本由 `paragraphs` 组成，每段包含 `paragraph_no`、`role_note`（段落论证功能，如“提出旧观点→转折引出核心论点”）、以及 `sentences` 数组：
- `id`：全局唯一，格式如 `2024-R1-P2-S3`（便于定位引用与回链）。
- `en`：干净校对后的英文原句（完形填空同时保留带空格标记版本 `en_with_blanks` 如 `{{1}}` 及填入正确答案后的完整还原句 `en_filled`；当 `answer_source == "missing_in_pdf"` 尚未补齐答案时，`en_filled` 允许暂为 `null`）。
- `zh`：自然信达的中文精译。
- `literal_zh`：结构直译对照（`is_complex: true` 时必填，帮助对比英汉思维差异）。
- `is_complex`：布尔值，标记是否为长难句/重点句。
- `difficulty`：1–5 整数。
- `syntax_segments`：有序片段数组（每段含 `text`、`role`（`subject` / `predicate` / `object` / `predicative` / `attribute` / `adverbial` / `clause` / `non_finite` / `insertion` / `connector` / `inversion` / `plain`）、可选 `note`），拼接后必须精确还原 `en`（或 `en_filled`），供 HTML 端一键成分着色、Word 端加粗/底纹/下划线标注。
- `syntax_outline`：分层括号/缩进树文本（如 `[主句] ... // (定语从句) ...`），方便打印阅读。
- `grammar_tags`：字符串数组，引用 `grammar_bank.json` 中的 `id`。
- `grammar_notes`：数组，针对**本句具体难点**的拆解步骤（禁止泛泛套话）。
- `vocab_refs`：数组，指向本套 `vocab` 列表的 `id`（标明在句中的具体触发词形 `surface`）。

### 6.3 词汇与搭配 `vocab`（每套内置）
每条词汇含：
- `id`（如 `2024-V014`）、`headword`（原形或搭配短语）、`phonetic`（可选，重难点/易读错词建议填写）、`pos`、`context_meaning`（真题语境义）、`base_meaning`（常见基础义，熟词僻义时突出对照）。
- `category`（枚举）：
  - `rare_meaning`（熟词僻义）
  - `collocation`（固定搭配/短语动词）
  - `confusable`（近义/形近易混与拼写坑）
  - `exam_core`（真题重难点核心词）
  - `writing_phrase`（写作亮点词伙/句型表达）
- `note`（用法边界、固定介词、真题替换词、易错拼写对比——如 `casual` vs `causal`、`increase in` vs `increase of`）。
- `sentence_ids`（关联例句 ID 数组）。
- `in_core_vocab`、`matched_core_word`、`core_unit`（如 `"List 2 · Day 19"`）：由 `build_vocab_index.py` **自动计算回填**，建库时不手工维护，避免与 `words.json` 失步。

### 6.4 题目与干扰项剖析 `questions`
适用于完形、阅读 A、新题型 B：
- `question_no`（整数）、`stem`（题干，完形可为空或含上下文提示）、`stem_zh`、`question_type`（细节题/推断题/主旨题/态度题/词义句意题/例证题/完形词义/完形逻辑/完形搭配/七选五/段落排序/小标题匹配等）。
- `options`：数组 `{ key, text, zh, is_correct, error_type, analysis }`：
  - `error_type`（仅干扰项填写）：`distorted`（偷换概念）、`not_mentioned`（无中生有）、`too_narrow`（以偏概全）、`too_broad`（过度概括）、`reversed_logic`（因果/正反倒置）、`too_absolute`（程度绝对）、`off_topic`（答非所问）、`wrong_collocation`（搭配错误）、`wrong_meaning`（词义不符）、`wrong_connector`（逻辑关系错）、`misplaced_cohesion`（指代/衔接错位）。
  - 完形填空要求**四个选项逐一给出辨析**（词义 + 搭配 + 为何不符合本空语境）。
- `correct_answer`（`missing_in_pdf` 草稿态可为 `null`）、`evidence_sentence_ids`（回链原文定位句）、`paraphrase_pair`（原文表达 ↔ 正确项同义替换）、`solution_steps`（简明解题路径）。

### 6.5 翻译专属 `translation_items`
- `question_no`、`sentence_id`（指向所在段落句子）、`underlined_en`、`official_zh`（对照末页参考译文；`external_verified` 时填写权威来源口径并附说明，`missing_in_pdf` 草稿态允许为 `null`）。
- `score_chunks`：3–4 个意群/采分点数组 `{ en_chunk, literal, polished, trap_note }`。
- `polished_zh`（最终参考译文）与 `pitfalls`（常见扣分点与代词指代还原提示）。

### 6.6 写作专属 `writing_task`
- `question_no`、`genre`（应用文/书信/通知/图画作文/图表作文/图画+图表混合）、`word_limit`、`points`、`directions_en`、`directions_zh`。
- `images`：数组 `{ path, caption, alt_text }`（从扫描 PDF 裁剪保存至 `exams/assets/YYYY/`，如漫画、柱状图、文字气泡说明——并在 `alt_text` 中忠实转写图中中文气泡和数字！）。
- `analysis`（审题立意、图画寓意/图表数据解读、段间逻辑提纲）。
- `model_essay`：标注 `content_origin: "authored_model_essay"`（因为 PDF 末页写作无官方范文，避免误认）、`word_count`、`paragraphs`（每段含英文、`zh`、段落功能说明、句型亮点与可复用模板骨架）。
- `reusable_frames`（可迁移模板句）与 `vocab_refs`（高亮词伙引用）。

### 6.7 跨年份语法专题库 `exams/grammar_bank.json`
每张专题卡延续 [2004.docx](file:///c:/Users/jiuhe/Desktop/English/material/2004.docx) 的结构：
- `id`（稳定英文 slug，如 `full_inversion_predicative`、`nested_attributive_clause`）
- `title`（如 `"表语前置倒装（全部倒装）"`）
- `category`（`倒装` | `从句` | `非谓语` | `虚拟与情态` | `特殊句型` | `比较与否定` | `省略与替代` | `衔接与逻辑`）
- `formula`（结构公式）
- `core_rules`（硬性使用条件数组，可含正反例）
- `pitfalls`（考试高频坑）
- `comparison_table`（可选 `{ headers: [...], rows: [[...], ...] }`，例如“表语前置全部倒装 vs 否定副词部分倒装”）
- `mnemonic`（记忆口诀）
- `mini_exercises`（判断/填空/改错小练习 `{ prompt, answer, explanation }`）
- `summary_tip`（一句话实战识别口诀）
- **注意**：专题卡内**不手工重复维护真题例句**；由双端构建脚本根据 `exams/data/*.json` 中句子的 `grammar_tags` **自动反向聚合**历年真实长难句（附年份、题型与跳转锚点）。

---

## 7. 视觉精读与校验工作流（Extraction & QA Pipeline）

**执行方式（已确认）**：不使用构建期外部视觉大模型 API 批处理脚本，亦不依赖 OCR 引擎；由 AI 助手在**交互会话内直接分批读取高清切图并精编 JSON**，配套确定性 Python/Node 工具链完成切图、词库匹配、校验与双端编译。

1. **切图预处理（`render_pages.py`）**：
   - 使用 `pdftoppm -png -r 200` 将唯一权威目录的 PDF 逐页渲染到 `exams/raw_pages/YYYY/`。
   - 基于像素方差/非白像素比例自动识别并标记纯白页（如 2001 年 p2），输出 `manifest.json` 供后续逐页核对。
2. **会话内逐页视觉精读录入 JSON**：
   - 按卷面顺序读取每页高清图片，录入完整原文、空格编号、下划线范围、选项与末页参考答案。
   - 遇写作漫画/图表页，按精确坐标裁剪出干净无水印的 PNG 保存至 `exams/assets/YYYY/`，并完整转录图中中文文字与图表数字。
   - **2004 年特别处理**：读取并融合 [2004.docx](file:///c:/Users/jiuhe/Desktop/English/material/2004.docx) 的现有译文、词汇辨析与“表语前置全部倒装”语法卡，修正已知拼写笔误并补齐未完成部分（阅读后半篇、翻译、写作）。
   - **答案缺失处理（已核实：`2001`、`2002`、`2003` 三年 PDF 均无答案页）**：由助手联网检索权威解析来源（如教育部考试中心解析 / 主流黄皮书口径）交叉核实答案与参考译文，写入时标记 `answer_source: "external_verified"` 并在 `answer_reference_note` 记录来源说明，供用户二次复核；暂未补齐前可先标为 `"missing_in_pdf"`。
3. **语法、词汇与解析精编**：
   - *默认决策（My Call）*：阶段 0 在 `exams/grammar_bank.json` 预置固化约 **25–30 张高频核心考研语法专题卡**（覆盖倒装、三大从句、非谓语、虚拟/情态、强调/省略/替代、比较/否定、插入语/同位语、衔接逻辑），降低跨批次返工；后续批次遇到罕见新语法再追加卡片（标 `added_in_batch`），默认仅向后生效（仅在明显高频时做定向回补，不做全量重审）。
   - 每个 `is_complex` 句必须同时有 `literal_zh`、`syntax_segments`、`syntax_outline`、至少 1 条针对该句的 `grammar_notes` 和合法 `grammar_tags`。
   - 完形 20 空逐空辨析四选项；阅读 A/新题型 B 逐题写明定位句、同义替换和每个干扰项的错因类型；写作编写高分原创范文（控制词数贴近题目要求）。
4. **词库自动关联（`build_vocab_index.py`）**：
   - 读取 [words.json](file:///c:/Users/jiuhe/Desktop/English/english_review/assets/data/words.json)，建立包含主词与 `derivatives` 的归一化索引（小写 + 基础词形还原规则），自动匹配每套 `vocab` 词条与 `en` 句中词形，回填 `in_core_vocab`、`matched_core_word`、`core_unit`，同时产出跨年份 `vocab_index.json`（含出现年份列表与总频次）。
5. **自动化校验门禁与状态流转（`validate.py`）**：
   - 校验项：
     - JSON Schema 结构合法；
     - 同一套内题号连续无重无漏，且 `questions` 答案与 `answer_summary` 完全一致；
     - `syntax_segments` 拼接结果精确等于对应 `en`（完形优先用 `en_filled`，缺失时用 `en_with_blanks`），避免漏词或标点漂移；
     - `grammar_tags`、`vocab_refs`、`sentence_ids`、`evidence_sentence_ids` 全部存在不悬空；
     - 图片路径真实存在且非空；
     - 黑名单水印/垃圾文本检测（`南山`、`小菊花`、`绝密`、`微信扫码`、`ANSWER SHEET` 异常残留等）；
     - 写作范文词数落在要求区间合理容差内（如 Part A 约 80–130 词，Part B 约 150–230 词，兼容 2001 年 200 词要求）。
   - *默认决策（My Call）*：支持**严格模式**（默认，未通过或存在 `missing_in_pdf` 禁止发布/编译定稿）和 **`--allow-missing-answers` 草稿模式**（仅降级为警告，供暂缺答案时预览版式，HTML 自动隐藏自动判分并标注“待核对答案”）。
   - *默认决策（My Call）*：**准确率验收状态流转**——单套录入并通过 `validate.py` 后为 `draft`；对**高风险易错字段**（完形空格编号、翻译下划线起止、漫画中文气泡/图表数字、选项文字与答案）完成独立二次看图复核后升为 `reviewed`；用户抽查认可后标记 `published`。

---

## 8. 双端输出规范（Dual-Target Renderers）

### 8.1 Word `.docx` 端
- **单年精析** `exams/output/docx/YYYY_英语一全卷精析.docx` 结构：
  1. 封面与本年考情速览（题型分布、重难点词统计、核心语法分布、是否在基础词库占比）
  2. 目录与使用说明（推荐“先刷后精读”三步法）
  3. 答案速查表
  4. 各模块精析：完形填空（带空原文 + 完整还原段精译/长难句拆解 + 20 空四选一辨析表）→ 阅读 Part A（Text 1–4 逐段精译/句法高亮 + 重点词汇 + 逐题定位与干扰项剖析）→ 新题型 Part B → 翻译 Part C（意群切分表 + 直译→意译 + 踩分提醒）→ 写作 Part A/B（嵌入原图 + 审题 + 范文及逐段拆解 + 模板句与词伙）
  5. 附录 A：本套命中的语法专题卡（公式框、规则、对比表、口诀、小练习，延续 `2004.docx` 风格）
  6. 附录 B：本套重难点词汇汇总表（按“熟词僻义 / 固定搭配 / 近义辨析 / 核心新增 / 已在基础词库”分组）
- **跨年总册**（随每批完成自动重编）：
  - `exams/output/docx/历年语法专题汇总.docx`（全部专题卡 + 历年命中真实长难句聚合）
  - `exams/output/docx/历年高频重难点词汇汇总.docx`（按跨年频次倒序 + 熟词僻义总表 + 易混辨析总表）
- **排版标准**：A4 纸张、打印友好、清晰页眉页脚与页码、合理分页防止标题/表格孤行；通过加粗/下划线/彩色浅底纹区分主干与从句成分（兼容黑白打印仍可读）。

### 8.2 独立单文件离线 HTML 端
- **硬约束**：零外部 CDN/字体/脚本/图片请求；CSS、JS、该年 JSON 数据与写作配图 Base64 全部内联进单个 `.html` 文件，Windows 双击即开。
- **单年交互精读页** `exams/output/html/YYYY_英语一交互精读.html`：
  - **目录导航**：侧栏按卷面模块跳转，带 `localStorage` 本地进度勾选（读完/已掌握）。
  - **学习模式切换**：`刷题模式`（隐藏译文、答案、解析与高亮，适合先做题自测） ↔ `精读模式`（展开译文与高亮）。
  - **长难句语法透视**：一键切换 `原句` / `主干高亮` / `全成分着色`，支持展开分层括号树、直译→意译对照、拆解步骤；点击任意语法标签弹出完整**语法专题抽屉/弹窗**（含公式、对比表、口诀、交互式自测小练习）。
  - **重难点词交互**：句内词条下划线/浅色标记，点击或悬浮弹出卡片（语境义、基础义、熟词僻义徽章、用法注意、是否在 `english_review` 词库及对应 List·Day）；支持过滤“熟词僻义 / 固定搭配 / 仅看未在基础词库”。
  - **客观题自测**：点击选项即时判定对错并高亮原文定位句与同义替换链，展开各干扰项错因标签；支持“仅看错题/重置记录”。
  - **写作交互区**：展示裁剪原图与图中文字说明、审题要点、范文（一键切换高亮亮点词伙/模板句型）。
- **跨年总入口** `exams/output/html/index.html`：
  - 2001–2024 进度卡片矩阵（状态、题型时期、词量/长难句数，一键打开对应单年 HTML）。
  - 跨年份**语法专题浏览器**（按分类筛选专题卡，下方聚合所有已完成年份的真实命中例句）。
  - 跨年份**重难点词汇检索引擎**（支持按词形/中文义搜索、按“频次 / 熟词僻义 / 未在基础词库”筛选并展示出处年份与例句）。

---

## 9. 分批推进路线图（Rollout Strategy — 已确认范围）

本轮实施计划聚焦 **阶段 0 + 阶段 1（双样板验收门禁）**；等用户试用 `.docx` 与 `.html` 满意后再启动阶段 2 剩余 22 套的详细批处理执行：

1. **阶段 0：基础设施搭建（纳入本轮计划）** — 建立 `exams/` 目录、JSON Schema、`grammar_bank.json`（预置 ~25–30 张核心考研语法专题卡）、`render_pages.py`、`validate.py`、`build_vocab_index.py`、`.docx` 与 `.html` 编译脚本，并用迷你 Fixture + 单元测试验证双端生成链路。
2. **阶段 1：双样板打磨与标准锁定（纳入本轮计划）** —
   - **2024 年**（最新 52 题现行题型 + 漫画/柱状图混合写作 + 完整答案页）；
   - **2004 年**（旧题型代表 + 融合升级已有 [2004.docx](file:///c:/Users/jiuhe/Desktop/English/material/2004.docx) 笔记）。
   请用户亲自试用生成的 `.docx` 与 `.html`，根据阅读手感校准样式、交互与解析深度后再进入阶段 2。
3. **阶段 2：剩余 22 套分批交付（阶段 1 验收后启动，默认倒序，每批完成即跑校验并重编总册与 `index.html`）**：
   - 批次 1：2023、2022、2021
   - 批次 2：2020、2019、2018
   - 批次 3：2017、2016、2015
   - 批次 4：2014、2013、2012
   - 批次 5：2011、2010、2009
   - 批次 6：2008、2007、2006、2005
   - 批次 7：2003、2002、2001（旧题型收尾；联网查证权威解析来源补全答案与翻译参考译文并标注 `external_verified`）

---

## 10. 留给实现阶段的细节（Left to the Builder）

以下事项由实现阶段自行敲定，不改变产品形态：
- **`.docx` 生成引擎选择**：推荐优先使用本机已有的 Node.js + `docx` 包（与当前机器无 `python-docx` 且已装 `npm 11.20.0` 更契合，也可参考本机 `docx` 生成最佳实践）；或新建独立 Python 虚拟环境装 `python-docx`。两者择一即可，不得污染系统全局环境。
- **配色与字体细节**：选择适合中英文混排且在 Windows 默认可用的字体栈（如微软雅黑 + Georgia/Calibri/Segoe UI），确保打印黑白灰度下仍能清晰区分语法成分；HTML 可附带浅色/护眼深色模式切换。
- **词形还原算法细节**：结合不规则动词/名词表与常见屈折后缀剥离，确保 `in_core_vocab` 匹配准确率高、误匹配少（如短词/专有名词不做激进词干截断）。
- **切图缓存保留**：`exams/raw_pages/` 默认保留本地供抽查校对，但生成脚本绝不引用 `raw_pages/` 作为最终成品资源（仅引用裁剪后的 `exams/assets/YYYY/`）。
- **脚本内部拆分与单元测试**：校验脚本和词形匹配逻辑需附带轻量测试覆盖典型边界（旧题型、缺答案页、熟词僻义、水印检测、`syntax_segments` 拼接一致性）。
