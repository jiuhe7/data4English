#!/usr/bin/env node
/**
 * Offline Word (.docx) compiler for Kaoyan English I exam JSON data.
 *
 * Modes:
 *   --mode exam --exam PATH --bank PATH --out PATH [--base-dir PATH] [--allow-missing-answers]
 *   --mode grammar-book --data-dir PATH --bank PATH --out PATH
 *   --mode vocab-book --vocab-index PATH --out PATH
 *   --mode all --data-dir PATH --bank PATH --vocab-index PATH --out-dir PATH [--base-dir PATH] [--allow-missing-answers]
 */

import fs from "node:fs";
import path from "node:path";
import { AlignmentType, BorderStyle, Document, Packer, Paragraph, ShadingType } from "docx";
import {
  ANSWER_SOURCE_LABELS,
  COLORS,
  ERROR_LABELS,
  ESSAY_ROLE_LABELS,
  FONT_LATIN_SERIF,
  FORMAT_ERA_LABELS,
  SECTION_TYPE_LABELS,
  SYNTAX_LABELS,
  VOCAB_CAT_LABELS,
  bodyPara,
  buildDocumentStyles,
  buildPngImageParagraph,
  buildSectionConfig,
  buildSyntaxLegend,
  buildSyntaxRuns,
  bulletItem,
  distributeWidths,
  h1,
  h2,
  h3,
  makeCalloutBox,
  makeEnglishRun,
  makeRun,
  makeStyledTable,
  pageBreakPara,
  readAndValidatePng,
  renderGrammarCardBlocks,
  spacer,
} from "./docx_components.mjs";

const REQUIRED_EXAM_FIELDS = [
  "year",
  "title",
  "format_era",
  "source_pdf",
  "page_count",
  "answer_source",
  "answer_summary",
  "status",
  "sections",
  "vocab",
];

const REQUIRED_BANK_FIELDS = ["version", "cards"];
const REQUIRED_VOCAB_INDEX_FIELDS = ["generated_at", "source_word_count", "exam_years", "entries"];

// ---------------------------------------------------------------------------
// CLI argument parsing & validation helpers
// ---------------------------------------------------------------------------
function parseArgs(argv) {
  const args = {};
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (!token.startsWith("--")) {
      throw new Error(`Unexpected positional argument: ${token}`);
    }
    const key = token.slice(2);
    if (key === "allow-missing-answers" || key === "help") {
      args[key] = true;
      continue;
    }
    const next = argv[i + 1];
    if (next === undefined || next.startsWith("--")) {
      throw new Error(`Missing value for option --${key}`);
    }
    args[key] = next;
    i += 1;
  }
  return args;
}

function requireArg(args, name) {
  const val = args[name];
  if (!val || typeof val !== "string") {
    throw new Error(`Missing required flag: --${name}`);
  }
  return val;
}

function loadJsonFile(filePath, label, requiredFields, arrayFields = []) {
  const resolved = path.resolve(filePath);
  if (!fs.existsSync(resolved) || !fs.statSync(resolved).isFile()) {
    throw new Error(`${label} file not found: ${resolved}`);
  }
  let data;
  try {
    data = JSON.parse(fs.readFileSync(resolved, "utf-8"));
  } catch (err) {
    throw new Error(`Invalid JSON in ${label} (${resolved}): ${err.message}`);
  }
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    throw new Error(`${label} must be a JSON object: ${resolved}`);
  }
  const missing = requiredFields.filter((field) => !(field in data) || data[field] === undefined);
  if (missing.length > 0) {
    throw new Error(
      `${label} is missing required top-level field(s) [${missing.join(", ")}]: ${resolved}`
    );
  }
  for (const field of arrayFields) {
    if (!Array.isArray(data[field])) {
      throw new Error(`${label} field "${field}" must be an array: ${resolved}`);
    }
  }
  return data;
}

function validateExamYear(year, label) {
  if (typeof year !== "number" || !Number.isInteger(year) || year < 2001 || year > 2024) {
    throw new Error(
      `${label} has invalid exam.year (${JSON.stringify(year)}); expected integer in 2001..2024`
    );
  }
  return year;
}

function resolveContainedPath(baseDir, relPath, label) {
  if (typeof relPath !== "string" || !relPath.trim()) {
    throw new Error(`${label} must be a non-empty relative path`);
  }
  if (relPath.includes("\0")) {
    throw new Error(`${label} contains null byte: ${JSON.stringify(relPath)}`);
  }
  if (
    path.isAbsolute(relPath) ||
    /^[a-zA-Z]:/.test(relPath) ||
    relPath.startsWith("\\\\") ||
    relPath.startsWith("//")
  ) {
    throw new Error(`${label} must be a relative path within ${path.resolve(baseDir)}: ${relPath}`);
  }
  const resolvedBase = path.resolve(baseDir);
  const resolvedTarget = path.resolve(resolvedBase, relPath);
  const rel = path.relative(resolvedBase, resolvedTarget);
  if (!rel || rel === ".." || rel.startsWith(`..${path.sep}`) || path.isAbsolute(rel)) {
    throw new Error(`${label} escapes base directory (${resolvedBase}): ${relPath}`);
  }
  return resolvedTarget;
}

async function writeDocxFile(doc, outPath) {
  const resolved = path.resolve(outPath);
  fs.mkdirSync(path.dirname(resolved), { recursive: true });
  const buffer = await Packer.toBuffer(doc);
  fs.writeFileSync(resolved, buffer);
  return resolved;
}

function buildSentenceMap(exam) {
  const map = new Map();
  for (const section of exam.sections || []) {
    for (const para of section.paragraphs || []) {
      for (const sent of para.sentences || []) {
        if (sent?.id) {
          map.set(sent.id, sent);
        }
      }
    }
  }
  return map;
}

function buildVocabMap(exam) {
  const map = new Map();
  for (const entry of exam.vocab || []) {
    if (entry?.id) {
      map.set(entry.id, entry);
    }
  }
  return map;
}

function listExamJsonPaths(dataDir) {
  const resolved = path.resolve(dataDir);
  if (!fs.existsSync(resolved) || !fs.statSync(resolved).isDirectory()) {
    throw new Error(`Data directory not found: ${resolved}`);
  }
  const files = fs
    .readdirSync(resolved)
    .filter((name) => name.toLowerCase().endsWith(".json"))
    .sort();
  return files.map((name) => path.join(resolved, name));
}

function countExamMetrics(exam) {
  let questionCount = 0;
  let sentenceCount = 0;
  let complexCount = 0;
  let totalPoints = 0;

  for (const section of exam.sections || []) {
    questionCount += (section.questions || []).length;
    questionCount += (section.translation_items || []).length;
    if (section.writing_task) questionCount += 1;
    if (typeof section.points === "number") totalPoints += section.points;
    for (const para of section.paragraphs || []) {
      for (const sent of para.sentences || []) {
        sentenceCount += 1;
        if (sent.is_complex) complexCount += 1;
      }
    }
  }

  const vocabList = exam.vocab || [];
  const inCoreCount = vocabList.filter((v) => Boolean(v.in_core_vocab)).length;
  const rareCount = vocabList.filter((v) => v.category === "rare_meaning").length;
  const corePct = vocabList.length ? `${((inCoreCount / vocabList.length) * 100).toFixed(1)}%` : "0.0%";

  return {
    questionCount,
    sentenceCount,
    complexCount,
    totalPoints,
    vocabCount: vocabList.length,
    inCoreCount,
    rareCount,
    corePct,
  };
}

function formatClozeBlankRuns(text, size = 18) {
  const str = String(text || "");
  const parts = str.split(/(\{\{\d+\}\})/g);
  return parts
    .filter((p) => p.length > 0)
    .map((part) => {
      const m = /^\{\{(\d+)\}\}$/.exec(part);
      if (m) {
        return makeEnglishRun(`  __${m[1]}__  `, {
          size,
          bold: true,
          color: COLORS.primary,
          shading: { type: ShadingType.CLEAR, color: "auto", fill: COLORS.primaryLight },
        });
      }
      return makeEnglishRun(part, { size, color: COLORS.text });
    });
}

// ---------------------------------------------------------------------------
// Single-year sentence & question renderers
// ---------------------------------------------------------------------------
function renderSentenceCard(sent, vocabMap, cardById) {
  const blocks = [];
  const hasDetail =
    Boolean(sent.is_complex) ||
    Boolean(sent.literal_zh) ||
    Boolean(sent.syntax_outline) ||
    (sent.grammar_notes && sent.grammar_notes.length > 0);

  const headerRuns = [
    makeRun(sent.id, { size: 15, bold: true, color: COLORS.primary }),
    makeRun(`  难度 ${"★".repeat(sent.difficulty || 1)}${"☆".repeat(Math.max(0, 5 - (sent.difficulty || 1)))}`, {
      size: 14,
      color: COLORS.amberBorder,
    }),
  ];
  if (sent.is_complex) {
    headerRuns.push(
      makeRun("  [长难句]", {
        size: 14,
        bold: true,
        color: COLORS.dangerBorder,
        shading: { type: ShadingType.CLEAR, color: "auto", fill: COLORS.dangerBg },
      })
    );
  }
  if (Array.isArray(sent.grammar_tags) && sent.grammar_tags.length > 0) {
    const tagTitles = sent.grammar_tags.map((t) => cardById.get(t)?.title || t);
    headerRuns.push(
      makeRun(`  语法：${tagTitles.join(" / ")}`, { size: 14, color: COLORS.purpleBorder })
    );
  }

  const contentParas = [
    bodyPara(headerRuns, { spacingAfter: 35, line: 235 }),
    bodyPara(buildSyntaxRuns(sent.syntax_segments, sent.en_filled || sent.en, 19), {
      spacingAfter: 35,
      line: 275,
    }),
    bodyPara(
      [
        makeRun("精译：", { size: 17, bold: true, color: COLORS.secondary }),
        makeRun(sent.zh || "", { size: 17, color: COLORS.text }),
      ],
      { spacingAfter: hasDetail ? 35 : 0, line: 260 }
    ),
  ];

  // Collect annotated segment notes for black-and-white clarity
  const segNotes = (sent.syntax_segments || []).filter(
    (seg) => seg?.role && seg.role !== "plain" && seg.note
  );
  if (segNotes.length > 0) {
    const noteRuns = [makeRun("成分注记：", { size: 15, bold: true, color: COLORS.secondary })];
    segNotes.forEach((seg, idx) => {
      const roleLabel = SYNTAX_LABELS[seg.role] || seg.role;
      noteRuns.push(
        makeRun(`[${roleLabel}] `, { size: 15, bold: true, color: COLORS.primary }),
        makeEnglishRun(seg.text, { size: 15, italics: true, color: COLORS.textSoft }),
        makeRun(`（${seg.note}）`, { size: 15, color: COLORS.textSoft })
      );
      if (idx < segNotes.length - 1) noteRuns.push(makeRun("；", { size: 15, color: COLORS.textMuted }));
    });
    contentParas.push(bodyPara(noteRuns, { spacingAfter: 30, line: 245 }));
  }

  if (sent.literal_zh) {
    contentParas.push(
      bodyPara(
        [
          makeRun("直译：", { size: 16, bold: true, color: COLORS.textSoft }),
          makeRun(sent.literal_zh, { size: 16, color: COLORS.textSoft }),
        ],
        { spacingAfter: 25, line: 250 }
      )
    );
  }
  if (sent.syntax_outline) {
    contentParas.push(
      bodyPara(
        [
          makeRun("句法大纲：", { size: 16, bold: true, color: COLORS.purpleBorder }),
          makeRun(sent.syntax_outline, { size: 16, color: COLORS.text }),
        ],
        { spacingAfter: 25, line: 255 }
      )
    );
  }
  if (Array.isArray(sent.grammar_notes) && sent.grammar_notes.length > 0) {
    sent.grammar_notes.forEach((note, idx) => {
      contentParas.push(
        bodyPara(
          [
            makeRun(idx === 0 ? "语法拆解：" : "          ", {
              size: 16,
              bold: true,
              color: COLORS.infoBorder,
            }),
            makeRun(`• ${note}`, { size: 16, color: COLORS.text }),
          ],
          { spacingAfter: idx === sent.grammar_notes.length - 1 ? 25 : 20, line: 250 }
        )
      );
    });
  }

  if (Array.isArray(sent.vocab_refs) && sent.vocab_refs.length > 0) {
    const vRuns = [makeRun("本句词汇：", { size: 15, bold: true, color: COLORS.tipBorder })];
    sent.vocab_refs.forEach((ref, idx) => {
      const entry = vocabMap.get(ref.vocab_id);
      const label = entry
        ? `${entry.headword}${entry.context_meaning ? `（${entry.context_meaning}）` : ""}`
        : ref.surface;
      vRuns.push(makeRun(label, { size: 15, color: COLORS.textSoft }));
      if (idx < sent.vocab_refs.length - 1) vRuns.push(makeRun("  |  ", { size: 15, color: COLORS.borderDark }));
    });
    contentParas.push(bodyPara(vRuns, { spacingAfter: 0, line: 240 }));
  }

  if (sent.is_complex) {
    blocks.push(
      makeCalloutBox(null, contentParas, {
        fill: COLORS.purpleBg,
        borderColor: COLORS.purpleBorder,
      })
    );
  } else {
    blocks.push(
      makeCalloutBox(null, contentParas, {
        fill: COLORS.zebra,
        borderColor: COLORS.borderDark,
      })
    );
  }
  blocks.push(spacer(45));
  return blocks;
}

function renderQuestionBlock(q, isDraftMissing) {
  const blocks = [];
  const answerLabel =
    q.correct_answer && !isDraftMissing ? q.correct_answer : "待核对";

  const stemRuns = [
    makeRun(`第 ${q.question_no} 题`, { size: 19, bold: true, color: COLORS.primary }),
    makeRun(`  [${q.question_type || "题目"}]`, { size: 16, color: COLORS.textMuted }),
    makeRun(`  答案：`, { size: 16, bold: true, color: COLORS.secondary }),
    makeRun(answerLabel, {
      size: 16,
      bold: true,
      color: answerLabel === "待核对" ? COLORS.warnBorder : COLORS.tipBorder,
    }),
  ];
  blocks.push(bodyPara(stemRuns, { keepNext: true, spacingBefore: 100, spacingAfter: 35, line: 260 }));

  if (q.stem) {
    blocks.push(
      bodyPara([makeEnglishRun(q.stem, { size: 18, bold: true, color: COLORS.text })], {
        keepNext: true,
        spacingAfter: 20,
        line: 255,
      })
    );
  }
  if (q.stem_zh) {
    blocks.push(
      bodyPara(q.stem_zh, {
        size: 16,
        color: COLORS.textSoft,
        keepNext: true,
        spacingAfter: 40,
        line: 245,
      })
    );
  }

  // Option analysis table (4-option / A-G generic)
  const options = q.options || [];
  if (options.length > 0) {
    const widths = distributeWidths([0.55, 2.2, 1.15, 3.6]);
    const rows = options.map((opt) => {
      const right = Boolean(opt.is_correct) && !isDraftMissing;
      const statusText = right
        ? "✓ 正确选项"
        : opt.error_type
          ? ERROR_LABELS[opt.error_type] || opt.error_type
          : isDraftMissing
            ? "待核对"
            : "干扰项";
      const statusColor = right
        ? COLORS.tipBorder
        : isDraftMissing
          ? COLORS.warnBorder
          : COLORS.dangerBorder;
      const fill = right ? COLORS.tipBg : undefined;
      return [
        { content: opt.key || "", bold: true, alignment: AlignmentType.CENTER, fill, color: right ? COLORS.tipBorder : COLORS.primary },
        {
          content: [
            bodyPara([makeEnglishRun(opt.text || "", { size: 16, bold: right, color: COLORS.text })], {
              spacingAfter: opt.zh ? 18 : 0,
              line: 240,
            }),
            ...(opt.zh
              ? [bodyPara(opt.zh, { size: 15, color: COLORS.textMuted, spacingAfter: 0, line: 230 })]
              : []),
          ],
          fill,
        },
        { content: statusText, bold: true, color: statusColor, alignment: AlignmentType.CENTER, fill, size: 15 },
        { content: opt.analysis || "", fill, size: 15 },
      ];
    });
    blocks.push(makeStyledTable(["选项", "内容 / 释义", "正误 / 错因", "精析"], rows, widths));
  }

  // Evidence sentence IDs, paraphrase pair & solution steps
  const metaLines = [];
  if (Array.isArray(q.evidence_sentence_ids) && q.evidence_sentence_ids.length > 0) {
    metaLines.push(
      bodyPara(
        [
          makeRun("定位句：", { size: 15, bold: true, color: COLORS.primary }),
          makeRun(q.evidence_sentence_ids.join("、"), { size: 15, color: COLORS.textSoft }),
        ],
        { spacingAfter: 20, line: 240 }
      )
    );
  }
  if (q.paraphrase_pair) {
    metaLines.push(
      bodyPara(
        [
          makeRun("同义替换 / 逻辑链：", { size: 15, bold: true, color: COLORS.tipBorder }),
          makeEnglishRun(q.paraphrase_pair, { size: 15, color: COLORS.text }),
        ],
        { spacingAfter: 20, line: 240 }
      )
    );
  }
  if (Array.isArray(q.solution_steps) && q.solution_steps.length > 0) {
    q.solution_steps.forEach((step, idx) => {
      metaLines.push(
        bodyPara(
          [
            makeRun(`步骤 ${idx + 1}：`, { size: 15, bold: true, color: COLORS.secondary }),
            makeRun(step, { size: 15, color: COLORS.textSoft }),
          ],
          { spacingAfter: idx === q.solution_steps.length - 1 ? 0 : 18, line: 240 }
        )
      );
    });
  }
  if (metaLines.length > 0) {
    blocks.push(spacer(30));
    blocks.push(
      makeCalloutBox(null, metaLines, {
        fill: COLORS.grayBg,
        borderColor: COLORS.secondary,
      })
    );
  }

  blocks.push(spacer(65));
  return blocks;
}

// ---------------------------------------------------------------------------
// Single-year section renderers (dynamic by exam.sections)
// ---------------------------------------------------------------------------
function renderSectionBlocks(section, ctx) {
  const { vocabMap, cardById, baseDir, isDraftMissing, sectionIdx } = ctx;
  const blocks = [];
  const typeLabel = SECTION_TYPE_LABELS[section.type] || section.type;
  const ptsNote = typeof section.points === "number" ? `${section.points} 分` : null;
  const subtitle = [typeLabel, ptsNote].filter(Boolean).join(" · ");

  blocks.push(h1(`${sectionIdx}. ${section.section_label}`, { subtitle, pageBreakBefore: sectionIdx > 1 }));

  if (section.title) {
    blocks.push(
      bodyPara([makeEnglishRun(section.title, { size: 22, bold: true, color: COLORS.secondary })], {
        alignment: AlignmentType.CENTER,
        keepNext: true,
        spacingBefore: 40,
        spacingAfter: 60,
      })
    );
  }

  if (section.directions) {
    blocks.push(
      makeCalloutBox(
        "Directions",
        [
          bodyPara([makeEnglishRun(section.directions, { size: 16, italics: true, color: COLORS.textSoft })], {
            spacingAfter: 0,
            line: 250,
          }),
        ],
        { fill: COLORS.grayBg, borderColor: COLORS.borderDark }
      )
    );
    blocks.push(spacer(60));
  }

  // Cloze: show passage with blanks first
  if (section.type === "cloze" && Array.isArray(section.paragraphs) && section.paragraphs.length > 0) {
    blocks.push(h2("一、带空原文（先做题，再对精析）", { before: 80, after: 45 }));
    const blankParas = section.paragraphs.map((para) => {
      const runs = [makeRun(`P${para.paragraph_no}  `, { size: 16, bold: true, color: COLORS.primary })];
      (para.sentences || []).forEach((sent, sIdx) => {
        const text = sent.en_with_blanks || sent.en || "";
        runs.push(...formatClozeBlankRuns(text, 18));
        if (sIdx < para.sentences.length - 1) runs.push(makeEnglishRun(" ", { size: 18 }));
      });
      return bodyPara(runs, { spacingAfter: 55, line: 280 });
    });
    blocks.push(
      makeCalloutBox(null, blankParas, { fill: COLORS.white, borderColor: COLORS.primary })
    );
    blocks.push(spacer(60));
  }

  // Paragraphs & sentence-by-sentence breakdown
  if (Array.isArray(section.paragraphs) && section.paragraphs.length > 0) {
    const paraHeading =
      section.type === "cloze"
        ? "二、完整还原段 · 逐句精译与长难句拆解"
        : section.type === "translation"
          ? "一、完整语境与逐句拆解"
          : "一、篇章精读与长难句拆解";
    blocks.push(h2(paraHeading, { before: 90, after: 45 }));

    for (const para of section.paragraphs) {
      blocks.push(
        h3(`第 ${para.paragraph_no} 段`, { before: 95, after: 30, color: COLORS.primary })
      );
      if (para.role_note) {
        blocks.push(
          bodyPara(
            [
              makeRun("论证功能：", { size: 16, bold: true, color: COLORS.infoBorder }),
              makeRun(para.role_note, { size: 16, color: COLORS.textSoft }),
            ],
            { spacingAfter: 45, keepNext: true, line: 245 }
          )
        );
      }
      for (const sent of para.sentences || []) {
        blocks.push(...renderSentenceCard(sent, vocabMap, cardById));
      }
    }
  }

  // Questions (cloze / reading_a / reading_b_new_type / other)
  if (Array.isArray(section.questions) && section.questions.length > 0) {
    const qHeading =
      section.type === "cloze"
        ? "三、四选一辨析与解题步骤"
        : section.type === "reading_b_new_type"
          ? "二、选项匹配与衔接逻辑解析"
          : "二、逐题定位、同义替换与干扰项剖析";
    blocks.push(h2(qHeading, { before: 120, after: 45 }));
    for (const q of section.questions) {
      blocks.push(...renderQuestionBlock(q, isDraftMissing));
    }
  }

  // Translation items
  if (Array.isArray(section.translation_items) && section.translation_items.length > 0) {
    blocks.push(h2("二、划线句意群切分与踩分精析", { before: 120, after: 45 }));
    for (const item of section.translation_items) {
      blocks.push(
        h3(`第 ${item.question_no} 题（对应句 ${item.sentence_id}）`, {
          before: 95,
          after: 35,
          color: COLORS.primary,
        })
      );
      blocks.push(
        makeCalloutBox(
          "待译原句",
          [
            bodyPara([makeEnglishRun(item.underlined_en, { size: 19, bold: true, color: COLORS.text })], {
              spacingAfter: 0,
              line: 270,
            }),
          ],
          { fill: COLORS.infoBg, borderColor: COLORS.infoBorder }
        )
      );
      blocks.push(spacer(45));

      if (Array.isArray(item.score_chunks) && item.score_chunks.length > 0) {
        const widths = distributeWidths([2.1, 1.5, 1.6, 2.3]);
        const rows = item.score_chunks.map((chunk) => [
          { content: chunk.en_chunk, latin: FONT_LATIN_SERIF, bold: true, size: 15 },
          { content: chunk.literal, size: 15 },
          { content: chunk.polished, size: 15, color: COLORS.tipBorder, bold: true },
          { content: chunk.trap_note, size: 15, color: COLORS.textSoft },
        ]);
        blocks.push(
          makeStyledTable(["英文意群", "直译", "润色译法", "踩分与易错提醒"], rows, widths)
        );
        blocks.push(spacer(45));
      }

      const officialText =
        item.official_zh && !isDraftMissing ? item.official_zh : "待核对（原 PDF 缺失官方译文）";
      blocks.push(
        makeCalloutBox(
          "官方参考译文 vs 润色译文",
          [
            bodyPara(
              [
                makeRun("官方译文：", { size: 17, bold: true, color: COLORS.primary }),
                makeRun(officialText, {
                  size: 17,
                  color: officialText.startsWith("待核对") ? COLORS.warnBorder : COLORS.text,
                }),
              ],
              { spacingAfter: 35, line: 260 }
            ),
            bodyPara(
              [
                makeRun("润色译文：", { size: 17, bold: true, color: COLORS.tipBorder }),
                makeRun(item.polished_zh || "", { size: 17, color: COLORS.text }),
              ],
              { spacingAfter: 0, line: 260 }
            ),
          ],
          { fill: COLORS.tipBg, borderColor: COLORS.tipBorder }
        )
      );

      if (Array.isArray(item.pitfalls) && item.pitfalls.length > 0) {
        blocks.push(spacer(35));
        blocks.push(
          makeCalloutBox(
            "踩分提醒与常见失分点",
            item.pitfalls.map((p) =>
              bulletItem([makeRun(p, { size: 16, color: "7C2D12" })], {
                bulletChar: "⚠",
                bulletColor: COLORS.warnBorder,
                spacingAfter: 25,
              })
            ),
            { fill: COLORS.warnBg, borderColor: COLORS.warnBorder }
          )
        );
      }
      blocks.push(spacer(65));
    }
  }

  // Writing task
  if (section.writing_task) {
    const task = section.writing_task;
    blocks.push(
      bodyPara(
        [
          makeRun(`题号：第 ${task.question_no} 题`, { size: 17, bold: true, color: COLORS.primary }),
          makeRun(`  |  文体：${task.genre}`, { size: 17, color: COLORS.secondary }),
          makeRun(`  |  词数要求：${task.word_limit?.target_text || ""}`, { size: 17, color: COLORS.secondary }),
          makeRun(`  |  分值：${task.points} 分`, { size: 17, color: COLORS.secondary }),
        ],
        { spacingAfter: 55, line: 255 }
      )
    );

    blocks.push(
      makeCalloutBox(
        "题目要求（中英文）",
        [
          bodyPara([makeEnglishRun(task.directions_en || "", { size: 17, color: COLORS.text })], {
            spacingAfter: 35,
            line: 260,
          }),
          bodyPara(
            [
              makeRun("中文题意：", { size: 16, bold: true, color: COLORS.secondary }),
              makeRun(task.directions_zh || "", { size: 16, color: COLORS.textSoft }),
            ],
            { spacingAfter: 0, line: 250 }
          ),
        ],
        { fill: COLORS.grayBg, borderColor: COLORS.primary }
      )
    );
    blocks.push(spacer(55));

    // Embed PNG images (validates existence, signature, and IHDR dimensions)
    if (Array.isArray(task.images) && task.images.length > 0) {
      for (const img of task.images) {
        if (!img?.path || typeof img.path !== "string") {
          throw new Error(`Section ${section.id}: writing_task.images[].path must be a non-empty string`);
        }
        const fullImgPath = resolveContainedPath(
          baseDir,
          img.path,
          `Section ${section.id} writing_task.images[].path`
        );
        const pngInfo = readAndValidatePng(fullImgPath);
        blocks.push(...buildPngImageParagraph(pngInfo, img.caption, img.alt_text));
      }
    }

    // Topic intent / visual reading / outline
    blocks.push(h2("一、审题立意与行文提纲", { before: 90, after: 40 }));
    const analysisParas = [];
    if (task.analysis?.topic_intent) {
      analysisParas.push(
        bodyPara(
          [
            makeRun("审题立意：", { size: 17, bold: true, color: COLORS.primary }),
            makeRun(task.analysis.topic_intent, { size: 17 }),
          ],
          { spacingAfter: 30, line: 255 }
        )
      );
    }
    if (task.analysis?.visual_data_reading) {
      analysisParas.push(
        bodyPara(
          [
            makeRun("图表/图画解读：", { size: 17, bold: true, color: COLORS.infoBorder }),
            makeRun(task.analysis.visual_data_reading, { size: 17 }),
          ],
          { spacingAfter: 30, line: 255 }
        )
      );
    }
    if (Array.isArray(task.analysis?.outline) && task.analysis.outline.length > 0) {
      task.analysis.outline.forEach((step, idx) => {
        analysisParas.push(
          bulletItem([makeRun(step, { size: 16 })], {
            bulletChar: `${idx + 1}.`,
            bulletColor: COLORS.secondary,
            spacingAfter: idx === task.analysis.outline.length - 1 ? 0 : 25,
          })
        );
      });
    }
    blocks.push(
      makeCalloutBox(null, analysisParas, { fill: COLORS.infoBg, borderColor: COLORS.infoBorder })
    );
    blocks.push(spacer(55));

    // Model essay (clearly labeled as 原创参考范文 + word count)
    const essay = task.model_essay;
    if (essay && Array.isArray(essay.paragraphs)) {
      blocks.push(
        h2(`二、原创参考范文（${essay.word_count ?? 0} 词）`, {
          badge: "非官方范文 · 原创参考范文",
          before: 100,
          after: 40,
        })
      );

      // Full continuous essay box
      const essayParas = essay.paragraphs.map((p, idx) =>
        bodyPara([makeEnglishRun(p.en, { size: 18, color: COLORS.text })], {
          spacingAfter: idx === essay.paragraphs.length - 1 ? 0 : 50,
          line: 275,
        })
      );
      blocks.push(
        makeCalloutBox("原创参考范文全文", essayParas, {
          fill: COLORS.white,
          borderColor: COLORS.primary,
          cantSplit: false,
        })
      );
      blocks.push(spacer(55));

      // Paragraph-by-paragraph breakdown table
      blocks.push(h3("逐段功能、译文与句型亮点", { before: 70, after: 35, color: COLORS.secondary }));
      const pWidths = distributeWidths([1.15, 2.75, 2.0, 1.6]);
      const pRows = essay.paragraphs.map((p) => [
        {
          content: ESSAY_ROLE_LABELS[p.role] || p.role || "",
          bold: true,
          color: COLORS.primary,
          size: 15,
        },
        {
          content: [
            bodyPara([makeEnglishRun(p.en, { size: 15, color: COLORS.text })], {
              spacingAfter: p.zh ? 20 : 0,
              line: 235,
            }),
            ...(p.zh
              ? [bodyPara(p.zh, { size: 14, color: COLORS.textSoft, spacingAfter: 0, line: 230 })]
              : []),
          ],
        },
        {
          content: (p.highlights || []).map((h) => `• ${h}`).join("\n") || "—",
          size: 14,
          color: COLORS.tipBorder,
        },
        {
          content: p.frame_pattern || "—",
          latin: FONT_LATIN_SERIF,
          size: 14,
          color: COLORS.secondary,
        },
      ]);
      blocks.push(makeStyledTable(["段落功能", "英文段落与译文", "亮点表达", "句型模板"], pRows, pWidths));
      blocks.push(spacer(50));
    }

    // Reusable frames
    if (Array.isArray(task.reusable_frames) && task.reusable_frames.length > 0) {
      blocks.push(h3("可迁移模板句", { before: 70, after: 35, color: COLORS.tipBorder }));
      task.reusable_frames.forEach((frame) => {
        blocks.push(
          bulletItem([makeEnglishRun(frame, { size: 17, color: COLORS.text })], {
            bulletChar: "▸",
            bulletColor: COLORS.tipBorder,
            spacingAfter: 30,
          })
        );
      });
    }

    // Linked writing vocab
    if (Array.isArray(task.vocab_refs) && task.vocab_refs.length > 0) {
      const refLabels = task.vocab_refs
        .map((id) => vocabMap.get(id))
        .filter(Boolean)
        .map((v) => `${v.headword}（${v.context_meaning}）`);
      if (refLabels.length > 0) {
        blocks.push(
          bodyPara(
            [
              makeRun("关联写作词汇：", { size: 16, bold: true, color: COLORS.primary }),
              makeRun(refLabels.join("  |  "), { size: 16, color: COLORS.textSoft }),
            ],
            { spacingBefore: 40, spacingAfter: 60, line: 250 }
          )
        );
      }
    }
  }

  return blocks;
}

// ---------------------------------------------------------------------------
// Single-year Appendix B: Vocab grouping
// ---------------------------------------------------------------------------
function renderVocabAppendix(vocabList) {
  const blocks = [h1("附录 B：本套重难点词汇汇总", { pageBreakBefore: true })];

  if (!Array.isArray(vocabList) || vocabList.length === 0) {
    blocks.push(bodyPara("本套试卷暂无登记重难点词汇。", { color: COLORS.textMuted, italics: true }));
    return blocks;
  }

  const groups = [
    { key: "rare_meaning", title: "一、熟词僻义", filter: (v) => v.category === "rare_meaning" },
    { key: "collocation", title: "二、固定搭配", filter: (v) => v.category === "collocation" },
    { key: "confusable", title: "三、近义易混", filter: (v) => v.category === "confusable" },
    {
      key: "exam_core_new",
      title: "四、核心新增（未在基础词库）",
      filter: (v) => v.category === "exam_core" && !v.in_core_vocab,
    },
    { key: "writing_phrase", title: "五、写作亮点", filter: (v) => v.category === "writing_phrase" },
    {
      key: "in_core_vocab",
      title: "六、已在基础词库",
      filter: (v) => v.category === "exam_core" && Boolean(v.in_core_vocab),
    },
  ];

  const assigned = new Set();
  const nonEmptyGroups = groups
    .map((g) => {
      const items = vocabList.filter((v) => !assigned.has(v.id) && g.filter(v));
      items.forEach((v) => assigned.add(v.id));
      return { ...g, items };
    })
    .filter((g) => g.items.length > 0);

  const leftover = vocabList.filter((v) => !assigned.has(v.id));
  if (leftover.length > 0) {
    nonEmptyGroups.push({ key: "other", title: "七、其他词条", items: leftover });
  }

  const widths = distributeWidths([1.55, 1.9, 1.35, 2.7]);
  for (const grp of nonEmptyGroups) {
    blocks.push(h2(`${grp.title}（${grp.items.length} 条）`, { before: 120, after: 45 }));
    const rows = grp.items.map((v) => {
      const headLines = [
        bodyPara(
          [
            makeEnglishRun(v.headword, { size: 17, bold: true, color: COLORS.primary }),
            ...(v.pos ? [makeRun(`  ${v.pos}`, { size: 14, color: COLORS.textMuted })] : []),
          ],
          { spacingAfter: v.phonetic ? 15 : 0, line: 235 }
        ),
        ...(v.phonetic
          ? [bodyPara(v.phonetic, { size: 14, color: COLORS.textMuted, spacingAfter: 0, line: 220 })]
          : []),
      ];
      const meaningLines = [
        bodyPara(
          [
            makeRun("语境义：", { size: 15, bold: true, color: COLORS.text }),
            makeRun(v.context_meaning || "", { size: 15, color: COLORS.text }),
          ],
          { spacingAfter: v.base_meaning ? 15 : 0, line: 235 }
        ),
        ...(v.base_meaning
          ? [
              bodyPara(
                [
                  makeRun("基础义：", { size: 14, color: COLORS.textMuted }),
                  makeRun(v.base_meaning, { size: 14, color: COLORS.textSoft }),
                ],
                { spacingAfter: 0, line: 225 }
              ),
            ]
          : []),
      ];
      const coreLabel = v.in_core_vocab
        ? `已在基础词库${v.core_unit ? `\n(${v.core_unit})` : ""}`
        : "未在基础词库";
      const refText = Array.isArray(v.sentence_ids) && v.sentence_ids.length > 0
        ? `\n例句：${v.sentence_ids.join(", ")}`
        : "";
      return [
        { content: headLines },
        { content: meaningLines },
        {
          content: `${coreLabel}${refText}`,
          size: 14,
          color: v.in_core_vocab ? COLORS.tipBorder : COLORS.textSoft,
        },
        { content: v.note || "—", size: 15, color: COLORS.textSoft },
      ];
    });
    blocks.push(makeStyledTable(["词头 / 音标", "语境义 / 基础义", "词库与例句", "解析与笔记"], rows, widths));
    blocks.push(spacer(45));
  }

  return blocks;
}

// ---------------------------------------------------------------------------
// Single-year Answer Quick-Check table
// ---------------------------------------------------------------------------
function renderAnswerSummarySection(exam, isDraftMissing) {
  const blocks = [h1("答案速查表", { pageBreakBefore: false })];
  const entries = Object.entries(exam.answer_summary || {}).sort(
    ([a], [b]) => Number(a) - Number(b)
  );

  if (entries.length === 0) {
    blocks.push(bodyPara("暂无答案速查数据。", { color: COLORS.textMuted, italics: true }));
    return blocks;
  }

  const shortEntries = [];
  const longEntries = [];
  for (const [qNo, rawAns] of entries) {
    const val = isDraftMissing || rawAns === null || rawAns === "" ? "待核对" : String(rawAns);
    if (val.length <= 8) {
      shortEntries.push([qNo, val]);
    } else {
      longEntries.push([qNo, val]);
    }
  }

  if (shortEntries.length > 0) {
    const colsPerRow = 4;
    const widths = distributeWidths([0.7, 1.1, 0.7, 1.1, 0.7, 1.1, 0.7, 1.1]);
    const headers = ["题号", "答案", "题号", "答案", "题号", "答案", "题号", "答案"];
    const rows = [];
    for (let i = 0; i < shortEntries.length; i += colsPerRow) {
      const cells = [];
      for (let j = 0; j < colsPerRow; j += 1) {
        const pair = shortEntries[i + j];
        if (!pair) {
          cells.push({ content: "", fill: COLORS.zebra });
          cells.push({ content: "", fill: COLORS.zebra });
        } else {
          const [qNo, val] = pair;
          const isPending = val === "待核对";
          cells.push({
            content: qNo,
            bold: true,
            alignment: AlignmentType.CENTER,
            fill: COLORS.primaryLight,
            color: COLORS.primary,
            size: 16,
          });
          cells.push({
            content: val,
            bold: true,
            alignment: AlignmentType.CENTER,
            color: isPending ? COLORS.warnBorder : COLORS.tipBorder,
            fill: isPending ? COLORS.warnBg : COLORS.white,
            size: 16,
          });
        }
      }
      rows.push(cells);
    }
    blocks.push(makeStyledTable(headers, rows, widths, { zebra: false, headerAlign: AlignmentType.CENTER }));
    blocks.push(spacer(55));
  }

  if (longEntries.length > 0) {
    blocks.push(h3("主观题 / 翻译参考速查", { before: 70, after: 35, color: COLORS.secondary }));
    const widths = distributeWidths([0.9, 6.6]);
    const rows = longEntries.map(([qNo, val]) => [
      { content: qNo, bold: true, alignment: AlignmentType.CENTER, color: COLORS.primary, fill: COLORS.primaryLight },
      { content: val, color: val === "待核对" ? COLORS.warnBorder : COLORS.text, size: 16 },
    ]);
    blocks.push(makeStyledTable(["题号", "参考译文 / 说明"], rows, widths));
    blocks.push(spacer(55));
  }

  return blocks;
}

// ---------------------------------------------------------------------------
// Single-year document builder
// ---------------------------------------------------------------------------
export async function buildExamDocx(examPath, bankPath, outPath, opts = {}) {
  const resolvedExamPath = path.resolve(examPath);
  const baseDir = opts.baseDir
    ? path.resolve(opts.baseDir)
    : path.dirname(path.dirname(resolvedExamPath));
  const exam = loadJsonFile(resolvedExamPath, "Exam JSON", REQUIRED_EXAM_FIELDS, ["sections", "vocab"]);
  validateExamYear(exam.year, `Exam JSON (${resolvedExamPath})`);
  if (!exam.answer_summary || typeof exam.answer_summary !== "object" || Array.isArray(exam.answer_summary)) {
    throw new Error(`Exam JSON field "answer_summary" must be an object: ${resolvedExamPath}`);
  }
  const bank = loadJsonFile(bankPath, "Grammar bank JSON", REQUIRED_BANK_FIELDS, ["cards"]);
  const isDraftMissing = exam.answer_source === "missing_in_pdf";
  if (isDraftMissing && !opts.allowMissingAnswers) {
    throw new Error(
      `Exam ${exam.year} has answer_source="missing_in_pdf" (${resolvedExamPath}). ` +
        `Pass --allow-missing-answers to compile a draft DOCX marked with 待核对.`
    );
  }

  const vocabMap = buildVocabMap(exam);
  const cardById = new Map((bank.cards || []).map((c) => [c.id, c]));
  const metrics = countExamMetrics(exam);
  const eraLabel = FORMAT_ERA_LABELS[exam.format_era] || exam.format_era;
  const answerSrcLabel = ANSWER_SOURCE_LABELS[exam.answer_source] || exam.answer_source;

  const children = [];

  // 1. Cover & Exam Overview (封面与考情速览)
  children.push(spacer(220));
  children.push(
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 90 },
      children: [
        makeRun(` ${exam.year} `, {
          size: 26,
          bold: true,
          color: COLORS.white,
          shading: { type: ShadingType.CLEAR, color: "auto", fill: COLORS.primary },
        }),
        makeRun(`   ${eraLabel}`, { size: 19, color: COLORS.secondary, bold: true }),
      ],
    })
  );
  children.push(
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 80, after: 120, line: 380 },
      border: {
        bottom: { style: BorderStyle.SINGLE, size: 18, color: COLORS.primary, space: 10 },
      },
      children: [makeRun(exam.title, { size: 38, bold: true, color: COLORS.primary })],
    })
  );
  children.push(
    bodyPara("全卷精析 · 长难句拆解 · 语法专题卡 · 重难点词汇复盘（打印友好版）", {
      alignment: AlignmentType.CENTER,
      size: 20,
      color: COLORS.textMuted,
      spacingBefore: 60,
      spacingAfter: 180,
    })
  );

  // Draft / answer reference warning banner if applicable
  if (isDraftMissing || exam.answer_reference_note) {
    children.push(
      makeCalloutBox(
        isDraftMissing ? "⚠ 答案缺失 / 草稿待核对提示" : "答案来源说明",
        [
          bodyPara(
            exam.answer_reference_note || "原 PDF 未附官方答案，本卷所有答案项均已标记为“待核对”，仅供复盘核验。",
            { size: 17, color: "7C2D12", spacingAfter: 0 }
          ),
        ],
        { fill: COLORS.warnBg, borderColor: COLORS.warnBorder }
      )
    );
    children.push(spacer(90));
  }

  // Exam Overview (考情速览)
  children.push(h1("考情速览", { pageBreakBefore: false }));
  const metaWidths = distributeWidths([1.5, 2.25, 1.5, 2.25]);
  children.push(
    makeStyledTable(
      null,
      [
        [
          { content: "考试年份", bold: true, fill: COLORS.primaryLight, color: COLORS.primary },
          `${exam.year} 年`,
          { content: "题型时期", bold: true, fill: COLORS.primaryLight, color: COLORS.primary },
          eraLabel,
        ],
        [
          { content: "答案来源", bold: true, fill: COLORS.primaryLight, color: COLORS.primary },
          { content: answerSrcLabel, color: isDraftMissing ? COLORS.warnBorder : COLORS.text, bold: isDraftMissing },
          { content: "审校状态", bold: true, fill: COLORS.primaryLight, color: COLORS.primary },
          exam.status,
        ],
        [
          { content: "原卷总分 / 题数", bold: true, fill: COLORS.primaryLight, color: COLORS.primary },
          `${metrics.totalPoints} 分 / ${metrics.questionCount} 题`,
          { content: "长难句数 / 总句数", bold: true, fill: COLORS.primaryLight, color: COLORS.primary },
          `${metrics.complexCount} 句 / ${metrics.sentenceCount} 句`,
        ],
        [
          { content: "重难点词统计", bold: true, fill: COLORS.primaryLight, color: COLORS.primary },
          `共 ${metrics.vocabCount} 条（熟词僻义 ${metrics.rareCount}）`,
          { content: "基础词库占比", bold: true, fill: COLORS.primaryLight, color: COLORS.primary },
          `${metrics.inCoreCount} / ${metrics.vocabCount}（${metrics.corePct}）`,
        ],
        [
          { content: "源 PDF 文件", bold: true, fill: COLORS.primaryLight, color: COLORS.primary },
          exam.source_pdf,
          { content: "原卷页数", bold: true, fill: COLORS.primaryLight, color: COLORS.primary },
          `${exam.page_count} 页`,
        ],
      ],
      metaWidths,
      { zebra: false, bodySize: 16 }
    )
  );
  children.push(spacer(80));

  // Section distribution table
  children.push(h3("题型分布表", { before: 50, after: 35, color: COLORS.secondary }));
  const distWidths = distributeWidths([0.65, 2.7, 1.35, 0.85, 0.95, 1.0]);
  const distRows = (exam.sections || []).map((sec, idx) => {
    const qCnt =
      (sec.questions || []).length +
      (sec.translation_items || []).length +
      (sec.writing_task ? 1 : 0);
    const pCnt = (sec.paragraphs || []).length;
    return [
      { content: String(idx + 1), alignment: AlignmentType.CENTER },
      { content: sec.section_label, bold: true, color: COLORS.primary },
      SECTION_TYPE_LABELS[sec.type] || sec.type,
      { content: typeof sec.points === "number" ? `${sec.points}` : "—", alignment: AlignmentType.CENTER },
      { content: `${qCnt} 题`, alignment: AlignmentType.CENTER },
      { content: pCnt ? `${pCnt} 段` : "写作", alignment: AlignmentType.CENTER },
    ];
  });
  children.push(
    makeStyledTable(["序号", "模块名称", "题型类别", "分值", "题数", "语篇"], distRows, distWidths, {
      headerAlign: [
        AlignmentType.CENTER,
        AlignmentType.LEFT,
        AlignmentType.LEFT,
        AlignmentType.CENTER,
        AlignmentType.CENTER,
        AlignmentType.CENTER,
      ],
    })
  );

  // Page 2: Reading Guide & Navigation + Answer Summary
  children.push(pageBreakPara());
  children.push(h1("阅读指引与章节导航"));
  children.push(
    makeCalloutBox(
      "三步高效精学法",
      [
        bulletItem(
          [
            makeRun("第一步 · 先刷后精读：", { size: 17, bold: true, color: COLORS.primary }),
            makeRun("完形填空先做“带空原文”，阅读先完成题目再对照“逐段精译与干扰项错因表”。", { size: 17 }),
          ],
          { bulletChar: "1.", bulletColor: COLORS.primary, spacingAfter: 30 }
        ),
        bulletItem(
          [
            makeRun("第二步 · 长难句语法卡：", { size: 17, bold: true, color: COLORS.purpleBorder }),
            makeRun("结合双区分成分标注（主谓宾表/从句/非谓语/倒装）拆解紫色长难句框，并跳转附录 A 精练对应专题卡。", { size: 17 }),
          ],
          { bulletChar: "2.", bulletColor: COLORS.purpleBorder, spacingAfter: 30 }
        ),
        bulletItem(
          [
            makeRun("第三步 · 词汇复盘：", { size: 17, bold: true, color: COLORS.tipBorder }),
            makeRun("对照附录 B 的熟词僻义、固定搭配、近义易混与写作亮点分组完成二轮复习。", { size: 17 }),
          ],
          { bulletChar: "3.", bulletColor: COLORS.tipBorder, spacingAfter: 0 }
        ),
      ],
      { fill: COLORS.infoBg, borderColor: COLORS.infoBorder }
    )
  );
  children.push(spacer(55));
  children.push(buildSyntaxLegend());
  children.push(spacer(70));

  // Dynamic Navigation Table (ONLY lists sections actually present!)
  const navWidths = distributeWidths([0.9, 3.2, 1.5, 1.9]);
  const navRows = (exam.sections || []).map((sec, idx) => [
    { content: `第 ${idx + 1} 章`, alignment: AlignmentType.CENTER, bold: true, color: COLORS.primary },
    { content: sec.section_label, bold: true },
    SECTION_TYPE_LABELS[sec.type] || sec.type,
    typeof sec.points === "number" ? `${sec.points} 分` : "—",
  ]);
  navRows.push([
    { content: "附录 A", alignment: AlignmentType.CENTER, bold: true, color: COLORS.purpleBorder },
    { content: "本套命中的语法专题卡", bold: true },
    "语法复盘",
    "公式 / 对比表 / 小练习",
  ]);
  navRows.push([
    { content: "附录 B", alignment: AlignmentType.CENTER, bold: true, color: COLORS.tipBorder },
    { content: "本套重难点词汇汇总", bold: true },
    "词汇复盘",
    `共 ${metrics.vocabCount} 条`,
  ]);
  children.push(makeStyledTable(["章节", "内容标题", "类型", "说明"], navRows, navWidths));
  children.push(spacer(90));

  // Answer summary table
  children.push(...renderAnswerSummarySection(exam, isDraftMissing));

  // Page 3+: Dynamic exam sections
  children.push(pageBreakPara());
  (exam.sections || []).forEach((section, idx) => {
    children.push(
      ...renderSectionBlocks(section, {
        vocabMap,
        cardById,
        baseDir,
        isDraftMissing,
        sectionIdx: idx + 1,
      })
    );
  });

  // Appendix A: Referenced Grammar Cards
  const referencedTags = new Set();
  for (const section of exam.sections || []) {
    for (const para of section.paragraphs || []) {
      for (const sent of para.sentences || []) {
        for (const tag of sent.grammar_tags || []) {
          if (tag) referencedTags.add(tag);
        }
      }
    }
  }
  const hitCards = (bank.cards || []).filter((c) => referencedTags.has(c.id));
  const missingTags = [...referencedTags].filter((t) => !cardById.has(t));

  children.push(h1("附录 A：本套命中的语法专题卡", { pageBreakBefore: true }));
  if (hitCards.length === 0) {
    children.push(bodyPara("本套试卷未关联任何语法专题卡。", { color: COLORS.textMuted, italics: true }));
  } else {
    children.push(
      bodyPara(
        `本套试卷共命中 ${hitCards.length} 张语法专题卡，延续“公式框 → 硬性规则 → 易错坑 → 对比表 → 口诀 → 即时练习”体例。`,
        { size: 17, color: COLORS.textSoft, spacingAfter: 45 }
      )
    );
    hitCards.forEach((card, idx) => {
      children.push(...renderGrammarCardBlocks(card, { indexLabel: `A${idx + 1}.` }));
    });
  }
  if (missingTags.length > 0) {
    children.push(
      makeCalloutBox(
        "提示：未在语法库中找到的标签",
        [bodyPara(missingTags.join("、"), { size: 16, color: "7C2D12", spacingAfter: 0 })],
        { fill: COLORS.warnBg, borderColor: COLORS.warnBorder }
      )
    );
  }

  // Appendix B: Vocab Grouping
  children.push(...renderVocabAppendix(exam.vocab || []));

  const doc = new Document({
    title: exam.title,
    creator: "Kaoyan English I Offline Docx Builder",
    styles: buildDocumentStyles(),
    sections: [
      buildSectionConfig(`${exam.year} 年考研英语（一）`, "全卷精析打印版", children),
    ],
  });

  return writeDocxFile(doc, outPath);
}

// ---------------------------------------------------------------------------
// Cross-year Grammar Book builder (--mode grammar-book)
// ---------------------------------------------------------------------------
export async function buildGrammarBookDocx(dataDir, bankPath, outPath) {
  const bank = loadJsonFile(bankPath, "Grammar bank JSON", REQUIRED_BANK_FIELDS, ["cards"]);
  const examPaths = listExamJsonPaths(dataDir);
  const exams = examPaths.map((p) => {
    const exam = loadJsonFile(p, `Exam JSON (${path.basename(p)})`, REQUIRED_EXAM_FIELDS, ["sections", "vocab"]);
    validateExamYear(exam.year, `Exam JSON (${path.basename(p)})`);
    return exam;
  });

  const examplesByTag = new Map();
  let totalLinkedSentences = 0;
  const years = [...new Set(exams.map((e) => Number(e.year)))].sort((a, b) => a - b);

  for (const exam of [...exams].sort((a, b) => Number(b.year) - Number(a.year))) {
    for (const section of exam.sections || []) {
      const sectionLabel = section.section_label || SECTION_TYPE_LABELS[section.type] || "";
      for (const para of section.paragraphs || []) {
        for (const sent of para.sentences || []) {
          for (const tag of sent.grammar_tags || []) {
            if (!tag) continue;
            if (!examplesByTag.has(tag)) examplesByTag.set(tag, []);
            examplesByTag.get(tag).push({
              year: Number(exam.year),
              section_label: sectionLabel,
              sentence_id: sent.id,
              en: sent.en_filled || sent.en || "",
              zh: sent.zh || "",
              difficulty: sent.difficulty || 1,
              syntax_segments: sent.syntax_segments || [],
              syntax_outline: sent.syntax_outline || null,
            });
            totalLinkedSentences += 1;
          }
        }
      }
    }
  }

  const children = [];
  children.push(spacer(220));
  children.push(
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 110, line: 380 },
      border: {
        bottom: { style: BorderStyle.SINGLE, size: 18, color: COLORS.primary, space: 10 },
      },
      children: [makeRun("考研英语（一）历年语法专题汇总", { size: 40, bold: true, color: COLORS.primary })],
    })
  );
  children.push(
    bodyPara(
      `语法库版本 v${bank.version} · 共 ${(bank.cards || []).length} 张专题卡 · 聚合 ${years.length ? `${years[0]}–${years[years.length - 1]}` : "0"} 真题 ${totalLinkedSentences} 条例句`,
      { alignment: AlignmentType.CENTER, size: 19, color: COLORS.textMuted, spacingBefore: 80, spacingAfter: 180 }
    )
  );
  children.push(buildSyntaxLegend());
  children.push(spacer(90));

  // Overview index table of all grammar cards
  children.push(h1("专题目录与真题命中统计"));
  const idxWidths = distributeWidths([0.65, 2.2, 1.35, 2.2, 1.1]);
  const idxRows = (bank.cards || []).map((card, i) => [
    { content: String(i + 1), alignment: AlignmentType.CENTER },
    { content: card.title, bold: true, color: COLORS.primary },
    { content: card.category, alignment: AlignmentType.CENTER },
    { content: card.id, size: 14, color: COLORS.textMuted },
    {
      content: `${(examplesByTag.get(card.id) || []).length} 句`,
      alignment: AlignmentType.CENTER,
      bold: true,
      color: (examplesByTag.get(card.id) || []).length > 0 ? COLORS.tipBorder : COLORS.textMuted,
    },
  ]);
  children.push(
    makeStyledTable(["序号", "专题标题", "分类", "标签 ID", "命中例句"], idxRows, idxWidths, {
      headerAlign: [
        AlignmentType.CENTER,
        AlignmentType.LEFT,
        AlignmentType.CENTER,
        AlignmentType.LEFT,
        AlignmentType.CENTER,
      ],
    })
  );

  // Render every grammar card with reverse-aggregated sentences
  (bank.cards || []).forEach((card, i) => {
    children.push(pageBreakPara());
    children.push(
      ...renderGrammarCardBlocks(card, {
        indexLabel: `${i + 1}.`,
        aggregatedExamples: examplesByTag.get(card.id) || [],
      })
    );
  });

  const doc = new Document({
    title: "考研英语（一）历年语法专题汇总",
    creator: "Kaoyan English I Offline Docx Builder",
    styles: buildDocumentStyles(),
    sections: [
      buildSectionConfig("考研英语（一）历年语法专题汇总", "语法精析总册", children),
    ],
  });

  return writeDocxFile(doc, outPath);
}

// ---------------------------------------------------------------------------
// Cross-year Vocab Book builder (--mode vocab-book)
// ---------------------------------------------------------------------------
export async function buildVocabBookDocx(vocabIndexPath, outPath) {
  const index = loadJsonFile(vocabIndexPath, "Vocab index JSON", REQUIRED_VOCAB_INDEX_FIELDS, [
    "exam_years",
    "entries",
  ]);
  const allEntries = Array.isArray(index.entries) ? index.entries : [];
  const years = [...(index.exam_years || [])].sort((a, b) => a - b);

  // Sort high-frequency cross-year table: descending year count, occurrence count, key
  const sortedAll = [...allEntries].sort(
    (a, b) =>
      (b.years?.length || 0) - (a.years?.length || 0) ||
      (b.occurrence_count || 0) - (a.occurrence_count || 0) ||
      String(a.key || "").localeCompare(String(b.key || ""))
  );
  const rareEntries = sortedAll.filter((e) => e.category === "rare_meaning");
  const confusableEntries = sortedAll.filter((e) => e.category === "confusable");
  const inCoreCount = sortedAll.filter((e) => Boolean(e.in_core_vocab)).length;
  const corePct = sortedAll.length ? `${((inCoreCount / sortedAll.length) * 100).toFixed(1)}%` : "0.0%";

  const children = [];
  children.push(spacer(220));
  children.push(
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 110, line: 380 },
      border: {
        bottom: { style: BorderStyle.SINGLE, size: 18, color: COLORS.primary, space: 10 },
      },
      children: [makeRun("考研英语（一）历年高频重难点词汇汇总", { size: 38, bold: true, color: COLORS.primary })],
    })
  );
  children.push(
    bodyPara(
      `覆盖年份：${years.length ? `${years[0]}–${years[years.length - 1]}` : "暂无"}  ·  汇总词条 ${sortedAll.length} 条  ·  基础词库 ${index.source_word_count} 词`,
      { alignment: AlignmentType.CENTER, size: 19, color: COLORS.textMuted, spacingBefore: 80, spacingAfter: 180 }
    )
  );

  // Summary metrics table
  const sumWidths = distributeWidths([1.8, 1.8, 1.8, 2.1]);
  children.push(
    makeStyledTable(
      ["汇总词条总数", "熟词僻义专项", "近义/形近易混", "基础词库命中占比"],
      [
        [
          { content: `${sortedAll.length} 条`, alignment: AlignmentType.CENTER, bold: true, color: COLORS.primary, size: 20 },
          { content: `${rareEntries.length} 条`, alignment: AlignmentType.CENTER, bold: true, color: COLORS.warnBorder, size: 20 },
          { content: `${confusableEntries.length} 条`, alignment: AlignmentType.CENTER, bold: true, color: COLORS.purpleBorder, size: 20 },
          { content: `${inCoreCount} / ${sortedAll.length}（${corePct}）`, alignment: AlignmentType.CENTER, bold: true, color: COLORS.tipBorder, size: 20 },
        ],
      ],
      sumWidths,
      { zebra: false, headerAlign: AlignmentType.CENTER }
    )
  );
  children.push(spacer(80));
  children.push(
    makeCalloutBox(
      "使用说明",
      [
        bulletItem("第一部分：高频跨年总表（按出现年份数、总频次倒序排列）。", { bulletChar: "1.", bulletColor: COLORS.primary }),
        bulletItem("第二部分：熟词僻义专项总表（对比基础义与真题语境僻义）。", { bulletChar: "2.", bulletColor: COLORS.warnBorder }),
        bulletItem("第三部分：近义/形近易混总表（聚焦易混词义与辨析提示）。", { bulletChar: "3.", bulletColor: COLORS.purpleBorder, spacingAfter: 0 }),
      ],
      { fill: COLORS.infoBg, borderColor: COLORS.infoBorder }
    )
  );

  // Part 1: High-frequency cross-year table
  children.push(h1("第一部分：高频跨年总表", { pageBreakBefore: true }));
  if (sortedAll.length === 0) {
    children.push(bodyPara("词汇索引为空。", { color: COLORS.textMuted, italics: true }));
  } else {
    const widths = distributeWidths([0.5, 1.35, 0.9, 1.0, 1.85, 2.4]);
    const rows = sortedAll.map((entry, idx) => {
      const items = entry.items || [];
      const first = items[0] || {};
      const meanings = [...new Set(items.map((it) => it.context_meaning).filter(Boolean))].join("；");
      const coreText = entry.in_core_vocab
        ? `基础词库${entry.core_unit ? ` (${entry.core_unit})` : ""}`
        : "新增词";
      const sampleBlock = first.sample_en
        ? [
            bodyPara([makeEnglishRun(first.sample_en, { size: 14, color: COLORS.text })], {
              spacingAfter: first.sample_zh ? 15 : 0,
              line: 225,
            }),
            ...(first.sample_zh
              ? [bodyPara(first.sample_zh, { size: 13, color: COLORS.textMuted, spacingAfter: 0, line: 215 })]
              : []),
          ]
        : "—";
      return [
        { content: String(idx + 1), alignment: AlignmentType.CENTER, size: 15 },
        {
          content: [
            bodyPara([makeEnglishRun(entry.headword, { size: 16, bold: true, color: COLORS.primary })], {
              spacingAfter: 12,
              line: 225,
            }),
            bodyPara(coreText, {
              size: 13,
              color: entry.in_core_vocab ? COLORS.tipBorder : COLORS.textMuted,
              spacingAfter: 0,
              line: 210,
            }),
          ],
        },
        { content: VOCAB_CAT_LABELS[entry.category] || entry.category, size: 14, alignment: AlignmentType.CENTER },
        {
          content: `${(entry.years || []).length}年 / ${entry.occurrence_count}次\n${(entry.years || []).join(", ")}`,
          size: 13,
          alignment: AlignmentType.CENTER,
        },
        { content: meanings || "—", size: 14 },
        { content: sampleBlock },
      ];
    });
    children.push(
      makeStyledTable(["#", "词头 / 词库", "类别", "跨年 / 频次", "真题语境义", "代表例句"], rows, widths, {
        headerAlign: [
          AlignmentType.CENTER,
          AlignmentType.LEFT,
          AlignmentType.CENTER,
          AlignmentType.CENTER,
          AlignmentType.LEFT,
          AlignmentType.LEFT,
        ],
      })
    );
  }

  // Part 2: Rare meaning table (熟词僻义专项总表)
  children.push(h1("第二部分：熟词僻义专项总表", { pageBreakBefore: true }));
  if (rareEntries.length === 0) {
    children.push(bodyPara("暂无熟词僻义词条。", { color: COLORS.textMuted, italics: true }));
  } else {
    const widths = distributeWidths([1.3, 1.35, 1.5, 1.45, 2.4]);
    const rows = rareEntries.map((entry) => {
      const items = entry.items || [];
      const first = items[0] || {};
      const baseMeanings = [...new Set(items.map((it) => it.base_meaning).filter(Boolean))].join("；");
      const ctxMeanings = [...new Set(items.map((it) => it.context_meaning).filter(Boolean))].join("；");
      const notes = [...new Set(items.map((it) => it.note).filter(Boolean))].join("；");
      return [
        {
          content: `${entry.headword}\n${(entry.years || []).join(", ")}`,
          bold: true,
          color: COLORS.primary,
          latin: FONT_LATIN_SERIF,
          size: 15,
        },
        { content: baseMeanings || "—", size: 14, color: COLORS.textSoft },
        { content: ctxMeanings || "—", size: 14, bold: true, color: COLORS.warnBorder },
        { content: notes || "—", size: 14, color: COLORS.textSoft },
        {
          content: first.sample_en
            ? [
                bodyPara([makeEnglishRun(first.sample_en, { size: 14, color: COLORS.text })], {
                  spacingAfter: first.sample_zh ? 12 : 0,
                  line: 225,
                }),
                ...(first.sample_zh
                  ? [bodyPara(first.sample_zh, { size: 13, color: COLORS.textMuted, spacingAfter: 0, line: 215 })]
                  : []),
              ]
            : "—",
        },
      ];
    });
    children.push(
      makeStyledTable(["词头 / 年份", "常见基础义", "真题语境僻义", "辨析与提示", "真题例句"], rows, widths)
    );
  }

  // Part 3: Confusable words table (近义/形近易混总表)
  children.push(h1("第三部分：近义/形近易混总表", { pageBreakBefore: true }));
  if (confusableEntries.length === 0) {
    children.push(bodyPara("暂无近义/形近易混词条。", { color: COLORS.textMuted, italics: true }));
  } else {
    const widths = distributeWidths([1.3, 1.5, 2.3, 2.4]);
    const rows = confusableEntries.map((entry) => {
      const items = entry.items || [];
      const first = items[0] || {};
      const ctxMeanings = [...new Set(items.map((it) => it.context_meaning).filter(Boolean))].join("；");
      const notes = [...new Set(items.map((it) => it.note).filter(Boolean))].join("；");
      return [
        {
          content: `${entry.headword}\n${(entry.years || []).join(", ")}`,
          bold: true,
          color: COLORS.primary,
          latin: FONT_LATIN_SERIF,
          size: 15,
        },
        { content: ctxMeanings || "—", size: 14 },
        { content: notes || "—", size: 14, color: COLORS.purpleBorder },
        {
          content: first.sample_en
            ? [
                bodyPara([makeEnglishRun(first.sample_en, { size: 14, color: COLORS.text })], {
                  spacingAfter: first.sample_zh ? 12 : 0,
                  line: 225,
                }),
                ...(first.sample_zh
                  ? [bodyPara(first.sample_zh, { size: 13, color: COLORS.textMuted, spacingAfter: 0, line: 215 })]
                  : []),
              ]
            : "—",
        },
      ];
    });
    children.push(
      makeStyledTable(["词头 / 年份", "真题释义", "易混辨析说明", "真题例句"], rows, widths)
    );
  }

  const doc = new Document({
    title: "考研英语（一）历年高频重难点词汇汇总",
    creator: "Kaoyan English I Offline Docx Builder",
    styles: buildDocumentStyles(),
    sections: [
      buildSectionConfig("考研英语（一）历年高频重难点词汇汇总", "词汇总册", children),
    ],
  });

  return writeDocxFile(doc, outPath);
}

// ---------------------------------------------------------------------------
// Entrypoint
// ---------------------------------------------------------------------------
async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    console.log(
      [
        "Usage:",
        "  node build_docx.mjs --mode exam --exam PATH --bank PATH --out PATH [--base-dir PATH] [--allow-missing-answers]",
        "  node build_docx.mjs --mode grammar-book --data-dir PATH --bank PATH --out PATH",
        "  node build_docx.mjs --mode vocab-book --vocab-index PATH --out PATH",
        "  node build_docx.mjs --mode all --data-dir PATH --bank PATH --vocab-index PATH --out-dir PATH [--base-dir PATH] [--allow-missing-answers]",
      ].join("\n")
    );
    return;
  }

  const mode = requireArg(args, "mode");
  if (mode === "exam") {
    const out = await buildExamDocx(
      requireArg(args, "exam"),
      requireArg(args, "bank"),
      requireArg(args, "out"),
      {
        baseDir: args["base-dir"],
        allowMissingAnswers: Boolean(args["allow-missing-answers"]),
      }
    );
    console.log(`Built exam DOCX: ${out}`);
  } else if (mode === "grammar-book") {
    const out = await buildGrammarBookDocx(
      requireArg(args, "data-dir"),
      requireArg(args, "bank"),
      requireArg(args, "out")
    );
    console.log(`Built grammar-book DOCX: ${out}`);
  } else if (mode === "vocab-book") {
    const out = await buildVocabBookDocx(
      requireArg(args, "vocab-index"),
      requireArg(args, "out")
    );
    console.log(`Built vocab-book DOCX: ${out}`);
  } else if (mode === "all") {
    const dataDir = requireArg(args, "data-dir");
    const bankPath = requireArg(args, "bank");
    const vocabIndexPath = requireArg(args, "vocab-index");
    const outDir = path.resolve(requireArg(args, "out-dir"));
    const baseDir = args["base-dir"]
      ? path.resolve(args["base-dir"])
      : path.dirname(path.resolve(dataDir));
    const allowMissingAnswers = Boolean(args["allow-missing-answers"]);

    const examPaths = listExamJsonPaths(dataDir);
    for (const examPath of examPaths) {
      const exam = loadJsonFile(
        examPath,
        `Exam JSON (${path.basename(examPath)})`,
        REQUIRED_EXAM_FIELDS,
        ["sections", "vocab"]
      );
      const year = validateExamYear(exam.year, `Exam JSON (${path.basename(examPath)})`);
      const outPath = resolveContainedPath(
        outDir,
        `${year}_英语一全卷精析.docx`,
        `Output DOCX path for ${path.basename(examPath)}`
      );
      const built = await buildExamDocx(examPath, bankPath, outPath, {
        baseDir,
        allowMissingAnswers,
      });
      console.log(`Built exam DOCX: ${built}`);
    }

    const grammarOut = await buildGrammarBookDocx(
      dataDir,
      bankPath,
      path.join(outDir, "历年语法专题汇总.docx")
    );
    console.log(`Built grammar-book DOCX: ${grammarOut}`);

    const vocabOut = await buildVocabBookDocx(
      vocabIndexPath,
      path.join(outDir, "历年高频重难点词汇汇总.docx")
    );
    console.log(`Built vocab-book DOCX: ${vocabOut}`);
  } else {
    throw new Error(`Unsupported --mode "${mode}". Expected one of: exam, grammar-book, vocab-book, all`);
  }
}

main().catch((err) => {
  console.error(`[build_docx] ERROR: ${err.message}`);
  process.exit(1);
});
