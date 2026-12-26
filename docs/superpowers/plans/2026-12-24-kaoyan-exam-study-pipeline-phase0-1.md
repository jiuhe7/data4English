# 考研英语一真题精研与双端编译管线（阶段 0 + 阶段 1 双样板）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 搭建 `exams/` 结构化真题源数据工具链（Schema、切图、词库关联、校验门禁、语法专题库、Word `.docx` 与零依赖单文件离线 `.html` 双端编译器），并完成 **2024（现行题型）** 与 **2004（旧题型，融合升级 `material/2004.docx`）** 两套全卷全解析样板交付验收。

**Architecture:** 所有新增工程文件隔离在 `c:/Users/jiuhe/Desktop/English/exams/` 下，只读引用 `真题/真题及答案速查（2001-2024）/`、`material/2004.docx` 与 `english_review/assets/data/words.json`。确定性工具使用 Python 3.14 标准库编写（零额外 pip 依赖），Word `.docx` 编译使用隔离在 `exams/tools/package.json` 的 Node.js `docx` 包，2024 与 2004 真题数据由 AI 助手在会话内直接读高清切图精编 JSON 并经严格门禁校验后双端编译。

**Tech Stack:** Python 3.14.5 stdlib（`unittest`, `json`, `re`, `pathlib`, `subprocess`, `zlib`, `struct`, `base64`, `html`）、Node.js + `npm 11.20.0` + `docx`、`pdftoppm`（TeX Live 2026）。

**Spec:** [2026-12-24-kaoyan-exam-study-pipeline-design.md](file:///c:/Users/jiuhe/Desktop/English/docs/superpowers/specs/2026-12-24-kaoyan-exam-study-pipeline-design.md)

## Global Constraints

- 唯一权威真题输入目录：`c:/Users/jiuhe/Desktop/English/真题/真题及答案速查（2001-2024）/`（绝不读取重复副本目录，绝不删除/修改原有 `真题/`、`material/`、`english_review/`）。
- 仅只读访问 `english_review/assets/data/words.json`（2,648 条核心词，字段：`id`, `list`, `day`, `word`, `pos`, `meaning`, `derivatives`）。
- 零外部构建期 LLM/VLM API 或 OCR 依赖；不污染系统全局 Python 环境（`docx` 仅装入 `exams/tools/node_modules/`）。
- HTML 成品零外部 CDN、零 Google Fonts、零外部 JS/CSS/图片请求；CSS、JS、数据与写作配图 Base64 全部内联进单个 `.html` 文件，双击离线打开。
- 严格模式 `validate.py` 未通过禁止编译定稿；`--allow-missing-answers` 草稿模式仅降级 `missing_in_pdf` 缺答案为警告（供后续 2001–2003 草稿预览）。
- 黑名单水印/垃圾文本检测词：`南山`、`小菊花`、`绝密`、`微信扫码`、`ANSWER SHEET`。
- 写作范文须标注 `content_origin: "authored_model_essay"`；词数容差：Part A 约 `80–130` 词，Part B 约 `150–230` 词（2001 年旧题要求 200 词同样兼容）。
- 状态流转：`draft`（通过 `validate.py`）→ `reviewed`（高风险字段完成二次看图复核）→ `published`（用户抽查认可）。
- 本工作区根目录无 `.git` 仓库：各任务末尾用**检查点验证**替代 `git commit`（除非用户另行要求初始化 git）。
- 阶段 0+1 完成后暂停等待用户试用反馈，再规划剩余 22 套阶段 2 批次。

## Review Focus

1. **`syntax_segments` 拼接与原文字符级偏差（弯引号、破折号、双空格）**：从扫描件或 `2004.docx` 转录时极易混入直/弯引号或多余空格；`validate.py` 必须精确逐字比对并报出首个差异字符偏移与上下文片段，完形缺失答案时回退比对 `en_with_blanks`。
2. **离线 HTML 内联 JSON 遇到 `</script>`、`<`、`>`、`U+2028/2029` 导致解析崩溃或 XSS**：所有注入 `<script type="application/json">` 的字符串必须转义 `<` 为 `\u003c`（并转义 `\u2028`、`\u2029`），保证单文件 HTML 安全可靠。
3. **词形还原误匹配短词与多词搭配**：`words.json` 自动关联不得把短词/代词（如 `us`, `his`, `in`, `as`）错误词干截断，也不得把多词搭配（如 `with no success`）仅因包含 `with` 就误标 `in_core_vocab: true`。
4. **部分年份未建库时的 `index.html` 与缺失图片**：`index.html` 必须展示 2001–2024 全部 24 张卡片，已完成年份用相对链接可跳转，未完成年份禁用并标注“待整理”（绝不出现 404 死链）；引用的写作配图不存在或非有效 PNG 时编译器必须报错退出。
5. **非纯白扫描空白页与 `pdftoppm` 多种 PNG 色彩模式**：2001 p2 等双面扫描空白页含淡透墨点而非纯 `#FFFFFF`；`png_utils.py` 必须支持 color type `0/2/3/4/6`（不支持的隔行扫描 PNG 报明确错误），并用低墨水像素比例阈值（luminance `< 230` 像素占比 `< 0.002`）稳健判定空白页。

---

## File Structure

```text
exams/
├── schema/
│   ├── exam.schema.json            # 单套真题 JSON Schema（Draft 2020-12，弹性 sections + 可选 points）
│   ├── grammar_bank.schema.json    # 语法专题库 JSON Schema
│   └── vocab_index.schema.json     # 跨年份词库索引 JSON Schema
├── grammar_bank.json               # 28 张预置高频考研语法专题卡（含 2004.docx 全部倒装迁移卡）
├── data/
│   ├── 2024.json                   # 阶段 1 样板 A：现行 52 题全卷全解析
│   └── 2004.json                   # 阶段 1 样板 B：旧版 46 题全卷全解析（融合升级 material/2004.docx）
├── assets/
│   ├── 2024/                       # 裁剪出的 2024 Part B 漫画+柱状图原图 PNG
│   └── 2004/                       # 裁剪出的 2004 Writing #46 图画原图 PNG（如有）
├── raw_pages/
│   ├── 2024/                       # pdftoppm 切图缓存 + manifest.json
│   └── 2004/                       # pdftoppm 切图缓存 + manifest.json
├── vocab_index.json                # build_vocab_index.py 生成的跨年份词频与去重索引
├── tools/
│   ├── package.json                # 隔离依赖：仅安装 `docx`
│   ├── png_utils.py                # 纯 Python PNG 解码、空白页检测、坐标裁剪、PNG 合法性校验
│   ├── render_pages.py             # CLI：PDF 切图 + manifest.json；crop 子命令裁剪原图
│   ├── vocab_matcher.py            # 词形归一化、不规则表、保守后缀还原与 words.json 只读索引
│   ├── build_vocab_index.py        # CLI：回填 YYYY.json 的 core vocab 字段并生成 vocab_index.json
│   ├── validate.py                 # CLI：全量/单套/专题库校验门禁（严格模式与草稿模式）
│   ├── html_template.py            # 单文件离线 HTML 模板（CSS/JS，无外部资源）
│   ├── build_html.py               # CLI：编译单年交互精读 HTML + 24 年总入口 index.html
│   ├── docx_components.mjs         # 可复用 OOXML 组件（语法着色 Run、公式框、对比表、页眉页脚）
│   └── build_docx.mjs              # CLI：编译单年全卷精析 .docx + 跨年语法/词汇总册 .docx
├── tests/
│   ├── fixtures/
│   │   ├── mini_grammar_bank.json
│   │   ├── mini_exam_modern.json
│   │   ├── mini_exam_legacy.json
│   │   └── mini_words.json
│   ├── test_png_utils.py
│   ├── test_vocab_matcher.py
│   ├── test_validate.py
│   ├── test_build_html.py
│   └── test_build_docx.py
└── output/
    ├── docx/
    └── html/
```

---

### Task 1: 创建 JSON Schemas 与测试 Fixtures

**Files:**
- Create: `exams/schema/exam.schema.json`
- Create: `exams/schema/grammar_bank.schema.json`
- Create: `exams/schema/vocab_index.schema.json`
- Create: `exams/tests/fixtures/mini_grammar_bank.json`
- Create: `exams/tests/fixtures/mini_exam_modern.json`
- Create: `exams/tests/fixtures/mini_exam_legacy.json`
- Create: `exams/tests/fixtures/mini_words.json`

**Interfaces:**
- Produces:
  - `exam.schema.json` 定义顶层必填字段：`year`, `title`, `format_era` (`"legacy_2001_2004"` | `"modern_2005_2024"`), `source_pdf`, `page_count`, `answer_source` (`"pdf"` | `"external_verified"` | `"missing_in_pdf"`), `answer_reference_note` (string | null), `answer_summary` (object mapping `str(q_no)` → `str | null`), `status` (`"draft"` | `"reviewed"` | `"published"`), `sections` (array), `vocab` (array).
  - `section.type` 枚举：`cloze` | `reading_a` | `reading_b_new_type` | `translation` | `writing_a` | `writing_b` | `other`；可选整数 `points`。
  - `sentence.syntax_segments[].role` 枚举：`subject` | `predicate` | `object` | `predicative` | `attribute` | `adverbial` | `clause` | `non_finite` | `insertion` | `connector` | `inversion` | `plain`。
  - `vocab[].category` 枚举：`rare_meaning` | `collocation` | `confusable` | `exam_core` | `writing_phrase`。
  - `options[].error_type` 枚举（干扰项必填，正确项为 `null`）：`distorted` | `not_mentioned` | `too_narrow` | `too_broad` | `reversed_logic` | `too_absolute` | `off_topic` | `wrong_collocation` | `wrong_meaning` | `wrong_connector` | `misplaced_cohesion`。
  - `grammar_bank.json` 顶层：`{ "version": "1.0", "cards": [...] }`，每卡必填：`id`, `title`, `category` (`倒装`|`从句`|`非谓语`|`虚拟与情态`|`特殊句型`|`比较与否定`|`省略与替代`|`衔接与逻辑`), `formula`, `core_rules`, `pitfalls`, `mnemonic`, `mini_exercises`, `summary_tip`；可选：`comparison_table`, `added_in_batch`。
  - `vocab_index.json` 顶层：`{ "generated_at": str, "source_word_count": int, "exam_years": list[int], "entries": [...] }`，每条含 `key`, `headword`, `category`, `in_core_vocab`, `matched_core_word`, `core_unit`, `years`, `occurrence_count`, `items`。

- [ ] **Step 1: 创建三份 JSON Schema 文件**

在 `exams/schema/` 下写入 `exam.schema.json`、`grammar_bank.schema.json`、`vocab_index.schema.json`（Draft 2020-12，字段约束与上方 Interfaces 及 Spec 第 6 节逐项对齐；`en_filled`、`correct_answer`、`official_zh`、`answer_summary` 值均允许 `null` 以支持 `missing_in_pdf` 草稿态）。

- [ ] **Step 2: 创建四份最小 Fixture 文件**

- `mini_grammar_bank.json`：含 `full_inversion_predicative` 与 `nested_attributive_clause` 两张完整专题卡（含 `comparison_table` 与 `mini_exercises`）。
- `mini_exam_modern.json`：含 1 个完形（2 空，`en_with_blanks` + `en_filled` + 四选一辨析）、1 篇阅读 A（2 段、1 个 `is_complex: true` 长难句、1 题含干扰项剖析）、1 个新题型 B（1 题）、1 条翻译 C（含 `score_chunks`）、Writing A（约 95 词）与 Writing B（约 170 词，引用测试 PNG）。
- `mini_exam_legacy.json`：模拟 2004 旧题型（`format_era: "legacy_2001_2004"`，完形 + 阅读 A + 翻译 Part B `points: 10` + Writing #46，无新题型、无小作文）。
- `mini_words.json`：从 `english_review/assets/data/words.json` 结构复制 8 条真实风格记录（含 `derivatives`，覆盖 `interpret`、`suppress`、`hostile`、`allocate` 等）。

- [ ] **Step 3: 验证所有 Schema 与 Fixture 均可被 `json.load` 正常解析**

Run: `python -c "import json, pathlib; [json.loads(p.read_text('utf-8')) for p in pathlib.Path('exams').rglob('*.json')]; print('ALL JSON VALID')"`
Expected: `ALL JSON VALID`

---

### Task 2: PNG 处理工具与切图脚本（`png_utils.py` + `render_pages.py`）

**Files:**
- Create: `exams/tools/png_utils.py`
- Create: `exams/tools/render_pages.py`
- Test: `exams/tests/test_png_utils.py`

**Interfaces:**
- Produces in `exams/tools/png_utils.py`:
  - `PngImage` dataclass：`width: int`, `height: int`, `bit_depth: int`, `color_type: int`, `rows: list[bytes]`（已反滤波的 RGBA 8-bit 行或原始字节，统一提供 `to_rgba()`）
  - `read_png(path: Path) -> PngImage`（支持 color_type `0, 2, 3, 4, 6` 及 8-bit；1/2/4-bit 灰度/索引亦按行展开；隔行扫描 `interlace != 0` 抛 `ValueError("Unsupported interlaced PNG")`；非 PNG 签名抛 `ValueError`）
  - `write_png(path: Path, width: int, height: int, rgba_rows: list[bytes]) -> None`（写入标准 8-bit RGBA PNG，供裁剪与测试造图）
  - `dark_pixel_ratio(img: PngImage, luminance_threshold: int = 230) -> float`
  - `is_blank_page(path: Path, luminance_threshold: int = 230, ratio_threshold: float = 0.002) -> bool`
  - `crop_png(src: Path, dst: Path, box: tuple[int, int, int, int]) -> None`（`box = (left, top, right, bottom)`，越界抛 `ValueError`）
- Produces CLI in `exams/tools/render_pages.py`:
  - `python exams/tools/render_pages.py render --year 2024 [--dpi 200] [--pdf PATH] [--out-dir PATH]` → 调用 `pdftoppm -png -r <dpi>` 输出到 `exams/raw_pages/<year>/`，生成 `manifest.json`（字段：`year`, `source_pdf`, `dpi`, `page_count`, `pages: [{page_no, file, dark_ratio, is_blank, width, height}]`）。
  - `python exams/tools/render_pages.py crop --src PATH --dst PATH --box L,T,R,B`

- [ ] **Step 1: 编写失败测试 `exams/tests/test_png_utils.py`**

覆盖：
- `test_roundtrip_rgba_png`：写入 20×10 PNG 再读回宽高与像素一致。
- `test_blank_page_with_faint_bleed_through`：200×200 全白图中放入 50 个浅灰（RGB 180）透墨点（占比 `0.00125 < 0.002`），断言 `is_blank_page(...) is True`。
- `test_non_blank_page_with_text_like_pixels`：200×200 白图中放入 400 个深色像素（占比 `0.01 >= 0.002`），断言 `is_blank_page(...) is False`。
- `test_crop_png_and_bounds_error`：裁剪 `(2, 3, 12, 8)` 断言新图尺寸 `10×5` 且左上像素匹配源图 `(2, 3)`；越界 box 断言抛 `ValueError`。
- `test_invalid_png_and_interlaced_rejected`：非 PNG 文件断言抛 `ValueError`；IHDR 隔行位设为 `1` 断言抛 `ValueError`（含 `interlaced`）。
- `test_grayscale_and_rgb_and_palette_pngs_supported`：手工构造 8-bit color_type `0`（灰度）、`2`（RGB）、`3`（索引带 PLTE）最小合法 PNG，断言 `read_png` 均正确计算 `dark_pixel_ratio`。

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m unittest exams/tests/test_png_utils.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'png_utils'` 或导入错误)

- [ ] **Step 3: 实现 `exams/tools/png_utils.py` 与 `exams/tools/render_pages.py`**

`png_utils.py` 实现 PNG 签名校验、IHDR/PLTE/tRNS/IDAT 解析、全部 5 种 PNG filter（None/Sub/Up/Average/Paeth）反滤波、`dark_pixel_ratio`（公式 `0.299R + 0.587G + 0.114B`，alpha=0 视为白色）、`crop_png`、`write_png`。`render_pages.py` 使用 `argparse` 提供 `render` 与 `crop` 子命令，默认权威源路径 `真题/真题及答案速查（2001-2024）/{year}年真题及答案速查【公众号：南山 小菊花】.pdf`。

- [ ] **Step 4: 运行测试确认通过，并用 2001 年 PDF 或小测试核实 CLI 帮助**

Run: `python -m unittest exams/tests/test_png_utils.py -v; python exams/tools/render_pages.py --help`
Expected: 全部 6 个测试 PASS，`--help` 输出 `render` 与 `crop` 子命令。

---

### Task 3: 词库匹配与跨年索引（`vocab_matcher.py` + `build_vocab_index.py`）

**Files:**
- Create: `exams/tools/vocab_matcher.py`
- Create: `exams/tools/build_vocab_index.py`
- Test: `exams/tests/test_vocab_matcher.py`

**Interfaces:**
- Consumes: `english_review/assets/data/words.json`（只读；字段 `list`, `day`, `word`, `derivatives[{word}]`）。
- Produces in `exams/tools/vocab_matcher.py`:
  - `CoreMatch` dataclass：`matched_core_word: str`, `core_unit: str`（如 `"List 1 · Day 1"`）, `is_derivative: bool`
  - `CoreVocabIndex` class：
    - `@classmethod def from_json_path(cls, path: Path) -> CoreVocabIndex`
    - `def match(self, headword: str, category: str = "") -> CoreMatch | None`
- Produces CLI in `exams/tools/build_vocab_index.py`:
  - `python exams/tools/build_vocab_index.py [--data-dir exams/data] [--words-json english_review/assets/data/words.json] [--out exams/vocab_index.json] [--write-back]`
  - `--write-back` 时把 `in_core_vocab`、`matched_core_word`、`core_unit` 回填至每个 `YYYY.json` 的 `vocab` 条目（保持其余键顺序稳定、UTF-8 `indent=2`, `ensure_ascii=False`）。

- [ ] **Step 1: 编写失败测试 `exams/tests/test_vocab_matcher.py`**

覆盖：
- `test_exact_and_derivative_match`：`interpret` 与派生词 `interpretation` 均命中 `List 1 · Day 1`。
- `test_inflection_and_irregular_match`：`interpreting` / `suppressed` / `allocated` 均正确还原命中；内置常见不规则动词/复数（如 `mice→mouse`, `written→write`, `chose→choose`）。
- `test_short_words_not_over_stemmed`：`us`, `his`, `in`, `as`, `is`（长度 ≤ 3 或停用词）不做后缀截断，断言不误匹配单字母/无关词。
- `test_collocation_no_partial_word_false_positive`：多词搭配 `"with no success"`（`category="collocation"`）在词库仅有 `"success"` 时**不**误判为整条搭配命中（返回 `None`）；只有词库里真实存在完整短语时才命中。
- `test_build_vocab_index_aggregates_years_and_counts`：输入 `mini_exam_modern.json` 与 `mini_exam_legacy.json`，断言产出 `vocab_index.json` 含跨年 `years` 去重排序列表、`occurrence_count` 正确、按 `(-len(years), -occurrence_count, headword)` 排序。

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m unittest exams/tests/test_vocab_matcher.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: 实现 `vocab_matcher.py` 与 `build_vocab_index.py`**

- 归一化：去首尾空白、转小写、剥离首尾标点；若含空格或 `category in {"collocation", "writing_phrase"}`，仅做完整归一化短语精确匹配，绝不按单词拆开部分命中。
- 单字词形还原：仅对长度 `> 3` 且非停用词应用保守规则（`ies→y`, `ied→y`, `ing` 双写辅音或补 `e`, `ed` 双写辅音或补 `e`, `es`, `s`）+ 常用不规则映射表。
- `build_vocab_index.py` 同时支持直接函数调用 `build_index(exam_paths, words_path, out_path, write_back)` 供测试与 CLI 共用。

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m unittest exams/tests/test_vocab_matcher.py -v`
Expected: 全部 5 个测试 PASS。

---

### Task 4: 自动化校验门禁（`validate.py`）

**Files:**
- Create: `exams/tools/validate.py`
- Test: `exams/tests/test_validate.py`

**Interfaces:**
- Produces in `exams/tools/validate.py`:
  - `ValidationResult` dataclass：`errors: list[str]`, `warnings: list[str]`, property `ok -> bool` (`not self.errors`)
  - `validate_grammar_bank(bank: dict) -> ValidationResult`
  - `validate_exam(exam: dict, grammar_bank: dict, base_dir: Path, allow_missing_answers: bool = False) -> ValidationResult`
  - CLI：`python exams/tools/validate.py [--exam PATH | --all] [--bank PATH] [--allow-missing-answers] [--bank-only]`，失败时退出码为 `1` 并逐行打印 `[ERROR]` / `[WARN]`。

- [ ] **Step 1: 编写失败测试 `exams/tests/test_validate.py`**

覆盖：
- `test_valid_modern_and_legacy_fixtures_pass`：加载 `mini_exam_modern.json`（先在临时目录放一个合法 1×1 PNG 作为配图）与 `mini_exam_legacy.json`，断言 `result.ok is True` 且无 warnings。
- `test_syntax_segments_mismatch_reports_char_offset`：将 `en` 中弯引号 `’` 改为直引号 `'` 或插入双空格，断言报错信息包含差异字符偏移（如 `offset=`）及上下文片段。
- `test_dangling_refs_and_answer_mismatch_caught`：伪造不存在的 `grammar_tags`、`vocab_refs`、`evidence_sentence_ids`，以及 `questions[].correct_answer != answer_summary[q_no]`，断言全部报 ERROR。
- `test_watermark_blacklist_caught`：在某段 `zh` 或 `note` 中注入 `南山`、`微信扫码`、`绝密`，断言全部报 ERROR。
- `test_missing_answers_strict_vs_draft_mode`：设 `answer_source="missing_in_pdf"` 且 `correct_answer=null`、`en_filled=null`、`official_zh=null`；断言默认严格模式 `ok is False`，`--allow-missing-answers` 草稿模式 `ok is True` 且 `warnings` 非空；且 `syntax_segments` 在 `en_filled=null` 时回退比对 `en_with_blanks`。
- `test_essay_word_count_and_missing_image_caught`：Part A 写成 40 词或 Part B 缺 `content_origin="authored_model_essay"` 或图片路径不存在/非 PNG，断言全部报 ERROR。
- `test_complex_sentence_requires_full_analysis`：`is_complex: true` 句缺少 `literal_zh`、`syntax_outline`、`grammar_notes` 或 `grammar_tags` 时报 ERROR。
- `test_cloze_requires_all_four_options_analyzed`：完形任意选项 `analysis` 为空或干扰项 `error_type` 为空时报 ERROR。

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m unittest exams/tests/test_validate.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: 实现 `exams/tools/validate.py`**

使用纯 Python 检查所有枚举、必填字段、题号连续无重（按 `sections` 汇总全部客观题+翻译+写作题号，验证无重复、且每段内连续）、`answer_summary` 一致性、`syntax_segments` 精确拼接比对（返回首个不等下标 + ±12 字符窗口）、引用集合封闭检查、`png_utils.read_png` 校验配图存在且有效 PNG、水印黑名单全字段递归扫描（排除 `source_pdf` 字段！因文件名本身含“南山 小菊花”）、写作词数校验（按 `genre`/`word_limit` 解析或默认范围：Part A `80–130`，Part B `150–230`，兼容旧版 `200` 词要求取 `160–240`）。

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m unittest exams/tests/test_validate.py -v`
Expected: 全部 8 个测试 PASS。

---

### Task 5: 预置固化核心考研语法专题库（`exams/grammar_bank.json`）

**Files:**
- Create: `exams/grammar_bank.json`
- Verify via: `exams/tools/validate.py --bank-only`

**Interfaces:**
- Consumes: `exams/schema/grammar_bank.schema.json`、`material/2004.docx`（仅读取并迁移其中的「表语前置倒装（全部倒装）」专题卡，含完整规则、对比表、口诀、3 道小练习与原句复盘思路）。
- Produces: `exams/grammar_bank.json`（**28 张**高质量专题卡，覆盖全部 8 大类，每张卡均含真实可用公式、规则、易错坑、口诀、≥2 道小练习与实战识别 tip；无手工真题例句重复抄写）。

**28 张预置卡片 ID 清单（供后续 2024/2004 及阶段 2 统一引用）：**
- 倒装（3）：`full_inversion_predicative`（表语前置全部倒装，迁移升级自 `2004.docx`）、`partial_inversion_negative`（否定/半否定词句首部分倒装）、`inversion_only_so_conditional`（only/so/such/省 if 虚拟倒装）
- 从句（6）：`nested_attributive_clause`（嵌套定语从句）、`non_restrictive_which_as`（非限制性定语从句与 which/as 指代）、`prep_plus_relative_pronoun`（介词+关系代词定语从句）、`appositive_clause`（同位语从句 vs 定语从句辨析）、`nominal_clauses_subject_object`（主语/宾语/表语从句与形式主语 it）、`adverbial_clause_concession_condition`（让步/条件/方式/目的状语从句）
- 非谓语（4）：`participle_adverbial`（现在/过去分词作状语与逻辑主语）、`participle_attribute`（分词作后置定语 vs 定语从句）、`absolute_construction`（独立主格与 with 复合结构）、`infinitive_purpose_result_adj`（不定式作目的/结果/定语/逻辑宾补）
- 虚拟与情态（3）：`subjunctive_if_mixed`（条件虚拟与混合时间虚拟）、`subjunctive_wish_should`（wish/as if/建议命令类虚拟）、`modal_have_done_hedging`（情态动词 + have done 与学术委婉语气）
- 特殊句型（4）：`cleft_sentence_it_is`（强调句 `It is ... that ...` 与主语从句区分）、`there_be_variants`（there be 变形与存在句后置修饰）、`parenthetical_insertion`（插入语/破折号/双逗号分隔结构）、`it_formal_subject_object`（it 形式主语/形式宾语后置长成分）
- 比较与否定（3）：`comparison_structures`（比较级/倍数/as...as 与隐含比较）、`more_than_not_so_much`（`more than` / `no more than` / `not so much A as B`）、`partial_and_double_negation`（部分否定/双重否定/否定转移与隐含否定）
- 省略与替代（3）：`ellipsis_in_clauses`（状语从句/并列结构中的省略）、`substitution_that_those_do`（`that/those/one/do` 指代替代防歧义）、`parallel_structure_ellipsis`（长距离并列谓语/宾语与省略还原）
- 衔接与逻辑（2）：`cohesion_reference_chain`（代词指代链与名词复现衔接）、`discourse_transition_markers`（转折/递进/让步/因果篇章逻辑词）

- [ ] **Step 1: 编写 `exams/grammar_bank.json`**

先读取 `material/2004.docx` 中第 30–86 段（表语前置全部倒装专项笔记）确保完整保留对比表、4 条硬性规则与口诀“形介过分放句首，系动词接名词主；代词主语不倒装，不长不短不用倒”，再按上述 28 个 slug 完成全部高质量卡片（禁止敷衍套话，每张卡的 `comparison_table` 或 `core_rules` 必须切中考研高频陷阱）。

- [ ] **Step 2: 校验 `exams/grammar_bank.json`**

Run: `python exams/tools/validate.py --bank exams/grammar_bank.json --bank-only`
Expected: `OK: 28 grammar cards valid`（退出码 `0`）。

---

### Task 6: 独立单文件离线 HTML 编译器（`html_template.py` + `build_html.py`）

**Files:**
- Create: `exams/tools/html_template.py`
- Create: `exams/tools/build_html.py`
- Test: `exams/tests/test_build_html.py`

**Interfaces:**
- Produces in `exams/tools/build_html.py`:
  - `safe_json_for_script(obj: object) -> str`（转义 `<`→`\u003c`、`>`→`\u003e`、`&`→`\u0026`、`\u2028`→`\\u2028`、`\u2029`→`\\u2029`）
  - `build_exam_html(exam_path: Path, bank_path: Path, out_path: Path, allow_missing_answers: bool = False) -> Path`
  - `build_index_html(data_dir: Path, bank_path: Path, vocab_index_path: Path | None, out_path: Path) -> Path`
  - CLI：`python exams/tools/build_html.py [--exam PATH | --all] [--bank PATH] [--vocab-index PATH] [--out-dir exams/output/html] [--allow-missing-answers]`
- 输出文件名规范（严格遵循 Spec 8.2）：
  - 单年：`{out_dir}/{year}_英语一交互精读.html`
  - 总入口：`{out_dir}/index.html`

- [ ] **Step 1: 编写失败测试 `exams/tests/test_build_html.py`**

覆盖：
- `test_safe_json_for_script_escapes_script_breakout`：含 `</script>`, `<img onerror=1>`, `\u2028`, `A & B` 的数据经 `safe_json_for_script` 输出后不含原始 `</script>` 或 `<img`，且 `json.loads` 还原后与原对象完全相等。
- `test_build_exam_html_is_single_file_offline_with_base64_image`：编译 `mini_exam_modern.json`（配临时 1×1 PNG），断言：
  - 不包含任何 `http://` / `https://` 外部资源链接（`src="http`, `href="http`, `@import url`）；
  - 包含 `data:image/png;base64,` 内联写作配图；
  - 包含语法透视开关、刷题/精读模式、`localStorage`、专题抽屉、词汇过滤关键词与 `mini_exam_modern` 中全部题号。
- `test_build_exam_html_missing_answers_shows_draft_banner`：对 `missing_in_pdf` 草稿数据以 `allow_missing_answers=True` 编译，断言页面内标记 `待核对答案` 并关闭自动判分标志。
- `test_build_exam_html_missing_image_fails_loudly`：将图片路径改为不存在路径，断言抛 `FileNotFoundError` / `ValueError`。
- `test_build_index_html_renders_all_24_years_without_dead_links`：仅放入 `2024` 与 `2004` 两套数据时编译 `index.html`，断言 2001–2024 全部 24 个年份卡片都在；`2024` 与 `2004` 有 `href="./2024_英语一交互精读.html"` 和 `href="./2004_英语一交互精读.html"`；未完成的年份（如 `2023`、`2001`）标记 `待整理` 且**无** `href="./2023_..."`。

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m unittest exams/tests/test_build_html.py -v`
Expected: FAIL (`ModuleNotFoundError`)

- [ ] **Step 3: 实现 `exams/tools/html_template.py` 与 `exams/tools/build_html.py`**

UI 设计要点（全部内联、现代简洁学术精读风格，浅色纸感 + 深色护眼切换）：
- 左侧目录栏（桌面固定，窄屏可折叠）：卷面模块跳转 + 章节已读勾选（持久化在 `localStorage` key `kaoyan_en1_{year}_state`）。
- 顶部工具条：`精读模式 / 刷题模式` 切换、全局 `原句 / 主干高亮 / 全成分着色` 切换、主题浅/深切换、返回 `index.html` 链接。
- 句级渲染：点击高亮词汇弹浮层（语境义、基础义、熟词僻义徽章、用法注意、`in_core_vocab` 与 `core_unit`）；长难句显示难度星级、直译→意译、`syntax_outline` 括号树、具体拆解步骤；点击 `grammar_tags` 滑出右侧语法专题抽屉（公式、规则、坑点、对比表、口诀、可点击自测显示答案的小练习）。
- 题项渲染：刷题模式点击选项即时判正误、高亮原文 `evidence_sentence_ids` 定位句并展开 `paraphrase_pair` 与各干扰项错因标签；支持“仅看错题”与“重置作答”。
- 写作渲染：嵌入 Base64 原图与 `alt_text` 图中文字转写，审题提纲、范文支持一键高亮 `vocab_refs` 亮点词伙与 `reusable_frames` 模板句型。
- `index.html`：24 年进度矩阵 + 跨年语法专题浏览器（自动反向聚合已完成年份的真实长难句）+ 跨年重难点词汇实时搜索与筛选（频次 / 熟词僻义 / 未在基础词库）。

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m unittest exams/tests/test_build_html.py -v`
Expected: 全部 5 个测试 PASS。

---

### Task 7: Word `.docx` 编译器（`docx_components.mjs` + `build_docx.mjs`）

**Files:**
- Create: `exams/tools/package.json`
- Create: `exams/tools/docx_components.mjs`
- Create: `exams/tools/build_docx.mjs`
- Test: `exams/tests/test_build_docx.py`

**Interfaces:**
- Consumes: `exams/data/*.json`, `exams/grammar_bank.json`, `exams/vocab_index.json`（总册用），隔离安装的 npm 包 `docx`（位于 `exams/tools/node_modules/`）。
- Produces CLI in `exams/tools/build_docx.mjs`:
  - `node exams/tools/build_docx.mjs --mode exam --exam PATH --bank PATH --out PATH [--allow-missing-answers]`
  - `node exams/tools/build_docx.mjs --mode grammar-book --data-dir exams/data --bank PATH --out PATH`
  - `node exams/tools/build_docx.mjs --mode vocab-book --vocab-index PATH --out PATH`
  - `node exams/tools/build_docx.mjs --mode all --data-dir exams/data --bank PATH --vocab-index PATH --out-dir exams/output/docx`
- 输出文件名规范（严格遵循 Spec 8.1）：
  - 单年：`{out_dir}/{year}_英语一全卷精析.docx`
  - 跨年语法总册：`{out_dir}/历年语法专题汇总.docx`
  - 跨年词汇总册：`{out_dir}/历年高频重难点词汇汇总.docx`

- [ ] **Step 1: 在 `exams/tools/` 初始化 `package.json` 并仅安装 `docx`**

Create `exams/tools/package.json`（`"type": "module"`, `"private": true`, dependency `"docx"`），运行 `npm --prefix exams/tools install docx`。确认未修改工作区根目录或 `english_review/`。

- [ ] **Step 2: 编写失败测试 `exams/tests/test_build_docx.py`**

通过 `subprocess.run(["node", "exams/tools/build_docx.mjs", ...])` 测试：
- `test_single_year_modern_docx_valid_ooxml_and_embeds_image`：编译 `mini_exam_modern.json` + `mini_grammar_bank.json` 生成临时 `.docx`，用 Python `zipfile` 打开断言：存在 `[Content_Types].xml`, `word/document.xml`, `word/media/*`（至少 1 张 PNG）；XML 解析合法；文档文本包含考情速览、答案速查表、语法专题卡（含 `表语前置倒装` 与对比表）、词汇汇总分组与写作范文。
- `test_single_year_legacy_docx_valid`：编译 `mini_exam_legacy.json` 断言正常输出且不包含“新题型”空节或死占位文本。
- `test_cross_year_grammar_and_vocab_books_generated`：运行 `--mode grammar-book` 与 `--mode vocab-book` 断言生成两份有效 OOXML，且 `历年语法专题汇总.docx` 自动反向聚合了 fixture 中挂有 `full_inversion_predicative` 标签的真实句。
- `test_missing_image_exits_nonzero`：写作图片路径不存在时 Node 进程返回非 0 退出码并输出明确错误。

- [ ] **Step 3: 运行测试确认失败**

Run: `python -m unittest exams/tests/test_build_docx.py -v`
Expected: FAIL（`build_docx.mjs` 不存在）

- [ ] **Step 4: 实现 `exams/tools/docx_components.mjs` 与 `exams/tools/build_docx.mjs`**

排版规范：
- A4 纸张（`11906 × 16838` twips），合理页边距，清晰页眉（年份/册名）与居中页脚页码。
- 字体栈：`ascii/hAnsi: "Calibri"`（正文）/`"Georgia"`（英文长难句），`eastAsia: "Microsoft YaHei"`，确保 Windows Word/WPS 中英文混排整洁。
- 语法成分 Run 样式（兼顾彩印与黑白灰度打印）：`subject` 加粗深蓝、`predicate` 加粗深红下划线、`object` 浅蓝底纹、`clause` 浅紫底纹、`non_finite` 浅绿底纹、`inversion` 橙色底纹加粗、`insertion` 灰色斜体。
- 结构严格按 Spec 8.1：封面与考情速览 → 使用说明与目录提示（含 Word 原生目录域占位或清晰章节导航表）→ 答案速查表 → 各模块全解析（完形带空原文+还原句精译+20空四选一辨析表、阅读 A、新题型 B、翻译意群切分表、写作嵌原图+审题+范文拆解+模板句）→ 附录 A 本套命中语法专题卡（延续 `2004.docx` 风格）→ 附录 B 重难点词汇分组表（熟词僻义/搭配/易混/核心新增/已在词库）。
- 表格均设置 `cantSplit`、`tableHeader`（跨页重复表头）与标题 `keepNext` 防止孤行；图片按 `png_utils` / PNG IHDR 读取真实像素宽高并等比缩放至页面安全宽度（≤ 15 cm）。

- [ ] **Step 5: 运行测试确认通过**

Run: `python -m unittest exams/tests/test_build_docx.py -v`
Expected: 全部 4 个测试 PASS。

---

### Task 8: 阶段 1 样板 A —— 2024 年全卷全解析建库与编译

**Files:**
- Generate: `exams/raw_pages/2024/` + `manifest.json`
- Create: `exams/assets/2024/`（裁剪后的 Part B 漫画与柱状图 PNG）
- Create: `exams/data/2024.json`
- Generate: `exams/output/docx/2024_英语一全卷精析.docx`
- Generate: `exams/output/html/2024_英语一交互精读.html`

**Interfaces:**
- Consumes: `真题/真题及答案速查（2001-2024）/2024年真题及答案速查【公众号：南山 小菊花】.pdf`、`exams/grammar_bank.json`、`english_review/assets/data/words.json`。
- Produces: `exams/data/2024.json`（`format_era: "modern_2005_2024"`, `answer_source: "pdf"`, 52 题完整全解析，`status: "reviewed"`）及对应双端成品。

- [ ] **Step 1: 切图渲染 2024 年全部 16 页 PDF**

Run: `python exams/tools/render_pages.py render --year 2024 --dpi 200`
Expected: 生成 `exams/raw_pages/2024/manifest.json` 与 16 张高清 PNG（记录是否含空白页）。

- [ ] **Step 2: 逐页视觉精读（分模块）并裁剪写作配图**

使用 `read_file`（`ImageOptions.MediaResolution: "high"`）逐页读取 2024 p2–p16（p1 封面仅核对年份与标题）：
- 完形填空（1–20）：完整原文（保留 `en_with_blanks` 与填入答案后的 `en_filled`）、选项 1–20 A–D、逐句精译、长难句拆解、20 空逐空四选项辨析。
- 阅读 Part A Text 1–4（21–40）：4 篇全文分段录入、段落论证功能、重点长难句 `syntax_segments`/`syntax_outline`/`grammar_tags`/`grammar_notes`、逐题定位句 + 同义替换 + 干扰项错因分析。
- 新题型 Part B（41–45）：完整题面与 A–G 选项、衔接逻辑分析与逐题错因。
- 翻译 Part C（46–50）：完整上下文段落、5 句划线范围核对、末页官方参考译文、意群采分切分表、直译→意译与踩分提醒。
- 写作 Part A（51）与 Part B（52）：用 `render_pages.py crop` 从 p15 裁剪干净无水印的漫画+柱状图保存至 `exams/assets/2024/writing_b_prompt.png`（并用 `read_file` 查看裁剪成品确保无切边/无页码水印），`alt_text` 忠实转写气泡中文文字与柱状图年份/数字（如 2020–2022 公园数量 406 / 532 / 670），编写高分原创范文（`authored_model_essay`）、逐段拆解、模板句与词伙。
- 词汇表：按熟词僻义、固定搭配、近义易混、核心新增、写作亮点精编并关联 `sentence_ids`。

- [ ] **Step 3: 独立二次视觉复核高风险字段，升为 `reviewed`**

重新对照原图逐项核验：
- 完形 `1–20` 空格编号与 `p16` 答案 100% 一致；
- 阅读 `21–40`、新题型 `41–45` 答案与 `p16` 一致，选项文字无错漏；
- 翻译 `46–50` 下划线起止与 `p16` 参考译文一致；
- 写作 Part B 漫画文字气泡与柱状图数值与裁剪图一致。
确认无误后将 `status` 设为 `"reviewed"`。

- [ ] **Step 4: 词库回填、严格校验与双端编译**

Run:
```powershell
python exams/tools/build_vocab_index.py --data-dir exams/data --write-back
python exams/tools/validate.py --exam exams/data/2024.json --bank exams/grammar_bank.json
python exams/tools/build_html.py --exam exams/data/2024.json --bank exams/grammar_bank.json --out-dir exams/output/html
node exams/tools/build_docx.mjs --mode exam --exam exams/data/2024.json --bank exams/grammar_bank.json --out exams/output/docx/2024_英语一全卷精析.docx
```
Expected: 全部退出码 `0`，无 ERROR/WARNING，产出 `2024_英语一全卷精析.docx` 与 `2024_英语一交互精读.html`。

---

### Task 9: 阶段 1 样板 B —— 2004 年全卷全解析建库与编译（融合升级 `material/2004.docx`）

**Files:**
- Generate: `exams/raw_pages/2004/` + `manifest.json`
- Create: `exams/assets/2004/`（如有写作配图）
- Create: `exams/data/2004.json`
- Generate: `exams/output/docx/2004_英语一全卷精析.docx`
- Generate: `exams/output/html/2004_英语一交互精读.html`

**Interfaces:**
- Consumes: `真题/真题及答案速查（2001-2024）/2004年真题及答案速查【公众号：南山 小菊花】.pdf`、`material/2004.docx`（只读）、`exams/grammar_bank.json`、`english_review/assets/data/words.json`。
- Produces: `exams/data/2004.json`（`format_era: "legacy_2001_2004"`, `answer_source: "pdf"`, 46 题：完形 1–20 + 阅读 A 21–40 + 翻译 Part B 41–45 + Writing #46，`status: "reviewed"`）及双端成品。

- [ ] **Step 1: 切图渲染 2004 年全部 15 页 PDF 并提取 `material/2004.docx` 文本供对照**

Run: `python exams/tools/render_pages.py render --year 2004 --dpi 200`
同时用 Python `zipfile` 读取 `material/2004.docx` 全文 148 段，列出已有优质解析：完形精译、固定搭配/辨析（`decrease in` vs `fewer opportunities`、`increase in` vs `increase of`、`casual` vs `causal`、`with no success`、`however` 连接误区等）、“表语前置全部倒装”例句（`Less well known is the advantage...`），并记录需修正的拼写笔误（`oneparent` → `one-parent`、`twoworkingparent` → `two-working-parent`、`wellknown` → `well-known`）。

- [ ] **Step 2: 逐页视觉精读录入 2004 全卷（兼容旧题型无新题型/无小作文）**

以原 PDF 扫描页为准核对英文原文（不盲信 `2004.docx` 旧稿），吸收其优质中文精译与语法/辨析要点，补齐未完成部分（阅读 Text 1 后半篇至 Text 4、翻译 Part B 41–45 与 p15 参考译文、Writing #46 审题 + 若有漫画/图表则裁剪保存至 `exams/assets/2004/` 并核查 + 原创高分范文）。确保 `Less well known is the advantage...` 等倒装句正确挂上 `full_inversion_predicative` 标签，与 `grammar_bank.json` 形成闭环。

- [ ] **Step 3: 独立二次视觉复核高风险字段，升为 `reviewed`**

核对完形 1–20 空格与 p15 答案、阅读 21–40 答案、翻译 41–45 下划线起止与官方译文、Writing #46 图画细节；确认 `points` 按原卷准确标注；设为 `status: "reviewed"`。

- [ ] **Step 4: 词库回填、严格校验与双端编译**

Run:
```powershell
python exams/tools/build_vocab_index.py --data-dir exams/data --write-back
python exams/tools/validate.py --exam exams/data/2004.json --bank exams/grammar_bank.json
python exams/tools/build_html.py --exam exams/data/2004.json --bank exams/grammar_bank.json --out-dir exams/output/html
node exams/tools/build_docx.mjs --mode exam --exam exams/data/2004.json --bank exams/grammar_bank.json --out exams/output/docx/2004_英语一全卷精析.docx
```
Expected: 全部退出码 `0`，无 ERROR/WARNING，产出 `2004_英语一全卷精析.docx` 与 `2004_英语一交互精读.html`。

---

### Task 10: 跨年汇总重编与阶段 1 全链路验收检查

**Files:**
- Generate: `exams/vocab_index.json`
- Generate: `exams/output/docx/历年语法专题汇总.docx`
- Generate: `exams/output/docx/历年高频重难点词汇汇总.docx`
- Generate: `exams/output/html/index.html`

- [ ] **Step 1: 全量重跑词库索引、全量严格校验、跨年双端重编**

Run:
```powershell
python exams/tools/build_vocab_index.py --data-dir exams/data --out exams/vocab_index.json --write-back
python exams/tools/validate.py --all --bank exams/grammar_bank.json
python exams/tools/build_html.py --all --bank exams/grammar_bank.json --vocab-index exams/vocab_index.json --out-dir exams/output/html
node exams/tools/build_docx.mjs --mode all --data-dir exams/data --bank exams/grammar_bank.json --vocab-index exams/vocab_index.json --out-dir exams/output/docx
```
Expected: 全部退出码 `0`，`exams/output/docx/` 下生成 4 个 `.docx`（2024、2004、语法总册、词汇总册），`exams/output/html/` 下生成 3 个 `.html`（2024、2004、`index.html`）。

- [ ] **Step 2: 运行全部单元测试 + 成品健康扫描**

Run:
```powershell
python -m unittest discover -s exams/tests -v
python -c "
import pathlib, re, zipfile, xml.etree.ElementTree as ET
for p in sorted(pathlib.Path('exams/output/html').glob('*.html')):
    t = p.read_text('utf-8')
    ext = re.findall(r'(?:src|href)=[\"\'](https?://[^\"\']+)', t, re.I)
    assert not ext, f'External link in {p.name}: {ext[:3]}'
    print('HTML OK:', p.name, f'{len(t)//1024}KB')
for p in sorted(pathlib.Path('exams/output/docx').glob('*.docx')):
    with zipfile.ZipFile(p) as z:
        ET.fromstring(z.read('word/document.xml'))
        media = [n for n in z.namelist() if n.startswith('word/media/')]
    print('DOCX OK:', p.name, f'{p.stat().st_size//1024}KB', 'media=', len(media))
"
```
Expected: 全部 `unittest` PASS；3 个 HTML 无任何外链；4 个 `.docx` OOXML 解析合法且 `2024` 含嵌图媒体文件。

- [ ] **Step 3: 确认未修改原有目录并交付用户试用验收**

确认 `english_review/`、`material/2004.docx`、`真题/` 未发生任何改动，列出全部样板成品 `file:///` 链接，请用户打开试用 `2024` 与 `2004` 的 `.docx` 和 `.html`（及 `index.html`）；待用户确认样式与解析深度满意后，再开启阶段 2（2023→2001 剩余 22 套）。

---

## Self-Review Check

- **Spec coverage**:
  - 唯一权威源目录与不碰原有目录 → Global Constraints + Task 2/8/9/10.
  - 弹性 schema 兼容 2001–2004 与 2005–2024、`points`、`answer_reference_note`、可空草稿字段 → Task 1 + Task 4.
  - 会话内视觉精读 + `pdftoppm` 切图 + 空白页检测 + 写作原图裁剪 → Task 2 + Task 8 + Task 9.
  - 28 张预置固化核心语法专题卡（含 `2004.docx` 表语前置倒装迁移）+ 反向聚合例句 → Task 5 + Task 6 + Task 7.
  - 与 `english_review/assets/data/words.json` 只读关联去重计频 → Task 3.
  - `validate.py` 全量门禁（严格 vs `--allow-missing-answers`）+ `draft → reviewed → published` → Task 4 + Task 8/9.
  - Word `.docx` 单年+跨年总册（A4、打印友好、中英文混排、嵌图） → Task 7.
  - 零依赖单文件离线 HTML 单年+24年 `index.html` → Task 6.
  - 阶段 0+1 双样板验收门禁（2024 + 2004） → Task 8/9/10.
- **Review Focus coverage**: 全部 5 条均已在对应 Task（Task 2/3/4/6）拥有明确单测断言。
- **Type & path consistency**: `exams/data/YYYY.json`、`exams/grammar_bank.json`、`exams/vocab_index.json`、`{year}_英语一交互精读.html`、`{year}_英语一全卷精析.docx`、`历年语法专题汇总.docx`、`历年高频重难点词汇汇总.docx`、`index.html` 在全部任务中完全一致。
- **Proportion**: 精简清晰，不含冗长实现源码转录，每个任务与步骤均可直接执行验证。
