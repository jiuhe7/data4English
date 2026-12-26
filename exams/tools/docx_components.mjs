/**
 * Reusable OOXML components and styling primitives for Kaoyan English I Word (.docx) output.
 */

import fs from "node:fs";
import path from "node:path";
import {
  AlignmentType,
  BorderStyle,
  Footer,
  Header,
  HeadingLevel,
  ImageRun,
  PageBreak,
  PageNumber,
  Paragraph,
  ShadingType,
  Table,
  TableCell,
  TableLayoutType,
  TableRow,
  TextRun,
  UnderlineType,
  VerticalAlign,
  WidthType,
} from "docx";

// ---------------------------------------------------------------------------
// Page geometry (A4 in twips: 11906 x 16838)
// ---------------------------------------------------------------------------
export const A4_WIDTH = 11906;
export const A4_HEIGHT = 16838;
export const PAGE_MARGIN = {
  top: 1020,
  right: 1020,
  bottom: 1020,
  left: 1020,
  header: 520,
  footer: 520,
};
export const CONTENT_WIDTH = A4_WIDTH - PAGE_MARGIN.left - PAGE_MARGIN.right; // 9866 twips (~17.4 cm)
export const MAX_IMAGE_WIDTH_PX = 540; // ~14.3 cm at 96 DPI, comfortably inside 17.4 cm
export const MAX_IMAGE_HEIGHT_PX = 680;

// ---------------------------------------------------------------------------
// Typography (Latin + EastAsia slots always set explicitly)
// ---------------------------------------------------------------------------
export const FONT_LATIN_BODY = "Calibri";
export const FONT_LATIN_SERIF = "Georgia";
export const FONT_CJK = "Microsoft YaHei";

export function makeFont(latin = FONT_LATIN_BODY) {
  return {
    ascii: latin,
    hAnsi: latin,
    cs: latin,
    eastAsia: FONT_CJK,
  };
}

// ---------------------------------------------------------------------------
// Print-friendly academic color palette
// ---------------------------------------------------------------------------
export const COLORS = {
  primary: "1E3A5F", // deep navy
  primaryLight: "EBF1F6",
  primaryBorder: "1E3A5F",
  secondary: "334E68", // slate
  text: "1E293B",
  textSoft: "475569",
  textMuted: "64748B",
  border: "CBD5E1",
  borderDark: "94A3B8",
  zebra: "F8FAFC",
  white: "FFFFFF",

  infoBg: "EFF6FF",
  infoBorder: "1D4ED8",
  warnBg: "FFF7ED",
  warnBorder: "C2410C",
  tipBg: "ECFDF5",
  tipBorder: "047857",
  dangerBg: "FEF2F2",
  dangerBorder: "B91C1C",
  purpleBg: "F5F3FF",
  purpleBorder: "6D28D9",
  grayBg: "F1F5F9",
  grayBorder: "64748B",
  amberBg: "FFFBEB",
  amberBorder: "B45309",
};

// ---------------------------------------------------------------------------
// Domain label dictionaries (consistent with HTML edition)
// ---------------------------------------------------------------------------
export const SYNTAX_LABELS = {
  subject: "主语",
  predicate: "谓语",
  object: "宾语",
  predicative: "表语",
  inversion: "倒装",
  attribute: "定语",
  adverbial: "状语",
  clause: "从句",
  non_finite: "非谓语",
  insertion: "插入语",
  connector: "连接词",
  plain: "普通",
};

export const ERROR_LABELS = {
  distorted: "偷换概念",
  not_mentioned: "未提及",
  too_narrow: "以偏概全",
  too_broad: "范围过大",
  reversed_logic: "逻辑倒置",
  too_absolute: "过于绝对",
  off_topic: "偏离主旨",
  wrong_collocation: "搭配不当",
  wrong_meaning: "词义误选",
  wrong_connector: "衔接词误用",
  misplaced_cohesion: "衔接错位",
};

export const VOCAB_CAT_LABELS = {
  rare_meaning: "熟词僻义",
  collocation: "固定搭配",
  confusable: "近义易混",
  exam_core: "核心词",
  writing_phrase: "写作亮点",
};

export const SECTION_TYPE_LABELS = {
  cloze: "完形填空",
  reading_a: "传统阅读",
  reading_b_new_type: "新题型",
  translation: "英译汉",
  writing_a: "应用文写作",
  writing_b: "大作文写作",
  other: "其他模块",
};

export const FORMAT_ERA_LABELS = {
  legacy_2001_2004: "早期题型（2001–2004）",
  modern_2005_2024: "现代题型（2005–2024）",
};

export const ANSWER_SOURCE_LABELS = {
  pdf: "原 PDF 附参考答案",
  external_verified: "外部来源核验答案",
  missing_in_pdf: "原 PDF 缺失官方答案（待核对草稿）",
};

export const ESSAY_ROLE_LABELS = {
  salutation: "称呼",
  opening: "开头段",
  introduction: "引入段",
  description: "图表/图画描述",
  body_purpose: "正文 · 写作目的",
  body_details: "正文 · 细节安排",
  body: "正文论证",
  analysis: "原因分析",
  conclusion: "总结与建议",
  sign_off: "落款",
};

// ---------------------------------------------------------------------------
// Syntax-segment Run styles (each role has a unique non-color (bold, italics,
// underline.type) signature so all 12 roles stay distinct even in 1-bit B&W print,
// while keeping sentence text clean for search/copy-paste)
// ---------------------------------------------------------------------------
export const SYNTAX_RUN_STYLES = {
  subject: {
    bold: true,
    color: "1E3A8A", // dark blue
    underline: { type: UnderlineType.THICK, color: "1E3A8A" },
  },
  predicate: {
    bold: true,
    color: "991B1B", // dark red
    underline: { type: UnderlineType.SINGLE, color: "991B1B" },
  },
  object: {
    color: "1E3A8A",
    underline: { type: UnderlineType.DASH, color: "1E3A8A" },
    shading: { type: ShadingType.CLEAR, color: "auto", fill: "DBEAFE" }, // soft blue
  },
  predicative: {
    bold: true,
    color: "0F766E", // teal
    underline: { type: UnderlineType.DOTTED, color: "0F766E" },
  },
  attribute: {
    italics: true,
    color: "334155",
    underline: { type: UnderlineType.DASHLONG, color: "334155" },
    shading: { type: ShadingType.CLEAR, color: "auto", fill: "E2E8F0" }, // soft slate
  },
  adverbial: {
    italics: true,
    color: "78350F",
    underline: { type: UnderlineType.DOTDASH, color: "78350F" },
    shading: { type: ShadingType.CLEAR, color: "auto", fill: "FEF3C7" }, // soft amber
  },
  clause: {
    color: "4C1D95",
    underline: { type: UnderlineType.WAVE, color: "4C1D95" },
    shading: { type: ShadingType.CLEAR, color: "auto", fill: "EDE9FE" }, // soft purple
  },
  non_finite: {
    color: "14532D",
    underline: { type: UnderlineType.DOUBLE, color: "14532D" },
    shading: { type: ShadingType.CLEAR, color: "auto", fill: "DCFCE7" }, // soft green
  },
  inversion: {
    bold: true,
    italics: true,
    color: "9A3412",
    underline: { type: UnderlineType.DOUBLE, color: "9A3412" },
    shading: { type: ShadingType.CLEAR, color: "auto", fill: "FFEDD5" }, // soft orange
  },
  insertion: {
    italics: true,
    color: "64748B", // muted gray italic
  },
  connector: {
    bold: true,
    color: "0F172A", // dark navy
    shading: { type: ShadingType.CLEAR, color: "auto", fill: "E2E8F0" },
  },
  plain: {
    color: COLORS.text,
  },
};

// ---------------------------------------------------------------------------
// Text helpers (avoid embedded newlines inside TextRun)
// ---------------------------------------------------------------------------
export function sanitizeInlineText(value) {
  if (value === null || value === undefined) return "";
  return String(value).replace(/\r?\n+/g, " ");
}

export function splitLines(value) {
  if (value === null || value === undefined) return [];
  return String(value)
    .split(/\r?\n/)
    .map((line) => line.trimEnd())
    .filter((line, idx, arr) => arr.length === 1 || line.length > 0);
}

export function makeRun(text, opts = {}) {
  const {
    latin = FONT_LATIN_BODY,
    size = 19, // 9.5 pt
    color = COLORS.text,
    bold = false,
    italics = false,
    underline = undefined,
    shading = undefined,
  } = opts;
  return new TextRun({
    text: sanitizeInlineText(text),
    font: makeFont(latin),
    size,
    color,
    bold,
    italics,
    ...(underline ? { underline } : {}),
    ...(shading ? { shading } : {}),
  });
}

export function makeEnglishRun(text, opts = {}) {
  return makeRun(text, { latin: FONT_LATIN_SERIF, ...opts });
}

export function bodyPara(content, opts = {}) {
  const {
    spacingBefore = 0,
    spacingAfter = 70,
    line = 285,
    alignment = AlignmentType.LEFT,
    indent = undefined,
    keepNext = false,
    keepLines = false,
    border = undefined,
    shading = undefined,
    size = 19,
    color = COLORS.text,
    latin = FONT_LATIN_BODY,
    bold = false,
    italics = false,
  } = opts;

  const children = Array.isArray(content)
    ? content
    : [makeRun(content, { size, color, latin, bold, italics })];

  return new Paragraph({
    alignment,
    keepNext,
    keepLines,
    spacing: { before: spacingBefore, after: spacingAfter, line },
    ...(indent ? { indent } : {}),
    ...(border ? { border } : {}),
    ...(shading ? { shading } : {}),
    children,
  });
}

export function multiLineParagraphs(text, opts = {}) {
  const lines = splitLines(text);
  if (!lines.length) return [];
  return lines.map((line) => bodyPara(line, opts));
}

export function spacer(after = 80) {
  return new Paragraph({
    spacing: { before: 0, after, line: 120 },
    children: [],
  });
}

export function pageBreakPara() {
  return new Paragraph({
    children: [new PageBreak()],
  });
}

// ---------------------------------------------------------------------------
// Headings (always keepNext so no orphaned headings)
// ---------------------------------------------------------------------------
export function h1(text, opts = {}) {
  const { pageBreakBefore = false, subtitle = null } = opts;
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    keepNext: true,
    keepLines: true,
    pageBreakBefore,
    spacing: { before: pageBreakBefore ? 0 : 240, after: 110, line: 320 },
    border: {
      bottom: { style: BorderStyle.SINGLE, size: 12, color: COLORS.primary, space: 4 },
    },
    children: [
      makeRun(text, { size: 30, bold: true, color: COLORS.primary }),
      ...(subtitle
        ? [makeRun(`  ${subtitle}`, { size: 18, color: COLORS.textMuted, bold: false })]
        : []),
    ],
  });
}

export function h2(text, opts = {}) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    keepNext: true,
    keepLines: true,
    spacing: { before: opts.before ?? 190, after: opts.after ?? 80, line: 300 },
    border: {
      left: { style: BorderStyle.SINGLE, size: 18, color: COLORS.primary, space: 6 },
    },
    children: [
      makeRun(text, { size: 24, bold: true, color: COLORS.primary }),
      ...(opts.badge
        ? [makeRun(`  [${opts.badge}]`, { size: 17, color: COLORS.textMuted, bold: false })]
        : []),
    ],
  });
}

export function h3(text, opts = {}) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3,
    keepNext: true,
    keepLines: true,
    spacing: { before: opts.before ?? 140, after: opts.after ?? 55, line: 280 },
    children: [makeRun(text, { size: 21, bold: true, color: opts.color ?? COLORS.secondary })],
  });
}

export function bulletItem(content, opts = {}) {
  const {
    bulletChar = "▪",
    bulletColor = COLORS.primary,
    size = 18,
    spacingAfter = 45,
    leftIndent = 260,
  } = opts;
  const runs = Array.isArray(content)
    ? content
    : [makeRun(content, { size, color: opts.color ?? COLORS.text })];
  return new Paragraph({
    spacing: { before: 0, after: spacingAfter, line: 270 },
    indent: { left: leftIndent, hanging: 150 },
    children: [
      makeRun(`${bulletChar} `, { size, bold: true, color: bulletColor }),
      ...runs,
    ],
  });
}

// ---------------------------------------------------------------------------
// Document styles, header & footer
// ---------------------------------------------------------------------------
export function buildDocumentStyles() {
  return {
    default: {
      document: {
        run: {
          font: makeFont(FONT_LATIN_BODY),
          size: 19,
          color: COLORS.text,
        },
        paragraph: {
          spacing: { line: 280 },
        },
      },
      heading1: {
        run: { font: makeFont(FONT_LATIN_BODY), size: 30, bold: true, color: COLORS.primary },
        paragraph: { keepNext: true, outlineLevel: 0 },
      },
      heading2: {
        run: { font: makeFont(FONT_LATIN_BODY), size: 24, bold: true, color: COLORS.primary },
        paragraph: { keepNext: true, outlineLevel: 1 },
      },
      heading3: {
        run: { font: makeFont(FONT_LATIN_BODY), size: 21, bold: true, color: COLORS.secondary },
        paragraph: { keepNext: true, outlineLevel: 2 },
      },
    },
  };
}

export function buildHeader(titleText, rightTag = "考研英语（一）全卷精析") {
  return new Header({
    children: [
      new Paragraph({
        alignment: AlignmentType.RIGHT,
        border: {
          bottom: { style: BorderStyle.SINGLE, size: 4, color: COLORS.border, space: 4 },
        },
        spacing: { after: 60 },
        children: [
          makeRun(sanitizeInlineText(titleText), { size: 15, color: COLORS.textMuted }),
          makeRun("  ·  ", { size: 15, color: COLORS.borderDark }),
          makeRun(sanitizeInlineText(rightTag), { size: 15, color: COLORS.primary, bold: true }),
        ],
      }),
    ],
  });
}

export function buildFooter() {
  return new Footer({
    children: [
      new Paragraph({
        alignment: AlignmentType.CENTER,
        border: {
          top: { style: BorderStyle.SINGLE, size: 4, color: COLORS.border, space: 4 },
        },
        spacing: { before: 60 },
        children: [
          makeRun("第 ", { size: 16, color: COLORS.textMuted }),
          new TextRun({
            children: [PageNumber.CURRENT],
            font: makeFont(FONT_LATIN_BODY),
            size: 16,
            color: COLORS.primary,
            bold: true,
          }),
          makeRun(" 页 / 共 ", { size: 16, color: COLORS.textMuted }),
          new TextRun({
            children: [PageNumber.TOTAL_PAGES],
            font: makeFont(FONT_LATIN_BODY),
            size: 16,
            color: COLORS.primary,
            bold: true,
          }),
          makeRun(" 页", { size: 16, color: COLORS.textMuted }),
        ],
      }),
    ],
  });
}

export function buildSectionConfig(headerText, rightTag, children, opts = {}) {
  return {
    properties: {
      page: {
        size: {
          width: A4_WIDTH,
          height: A4_HEIGHT,
        },
        margin: PAGE_MARGIN,
        ...(opts.pageNumberStart ? { pageNumbers: { start: opts.pageNumberStart } } : {}),
      },
      ...(opts.differentFirstPage ? { titlePage: true } : {}),
    },
    headers: {
      default: buildHeader(headerText, rightTag),
    },
    footers: {
      default: buildFooter(),
    },
    children,
  };
}

// ---------------------------------------------------------------------------
// Table helpers (always WidthType.DXA + FIXED layout + cantSplit + tableHeader)
// ---------------------------------------------------------------------------
export function distributeWidths(ratios, totalWidth = CONTENT_WIDTH) {
  const sum = ratios.reduce((acc, r) => acc + r, 0);
  const widths = ratios.map((r) => Math.floor((r / sum) * totalWidth));
  const used = widths.reduce((acc, w) => acc + w, 0);
  widths[widths.length - 1] += totalWidth - used;
  return widths;
}

const DEFAULT_CELL_BORDERS = {
  top: { style: BorderStyle.SINGLE, size: 4, color: COLORS.border },
  bottom: { style: BorderStyle.SINGLE, size: 4, color: COLORS.border },
  left: { style: BorderStyle.SINGLE, size: 4, color: COLORS.border },
  right: { style: BorderStyle.SINGLE, size: 4, color: COLORS.border },
};

export function makeCell(content, width, opts = {}) {
  const {
    fill = undefined,
    colSpan = undefined,
    rowSpan = undefined,
    borders = DEFAULT_CELL_BORDERS,
    margins = { top: 68, bottom: 68, left: 100, right: 100 },
    verticalAlign = VerticalAlign.TOP,
    alignment = AlignmentType.LEFT,
    size = 17,
    bold = false,
    color = COLORS.text,
    latin = FONT_LATIN_BODY,
  } = opts;

  let children;
  if (Array.isArray(content) && content.length > 0 && content[0] instanceof Paragraph) {
    children = content;
  } else if (Array.isArray(content)) {
    children = [bodyPara(content, { spacingAfter: 0, line: 250, alignment })];
  } else if (content instanceof Paragraph) {
    children = [content];
  } else {
    const lines = splitLines(content);
    children = lines.length
      ? lines.map((line, i) =>
          bodyPara(line, {
            spacingAfter: i === lines.length - 1 ? 0 : 28,
            line: 250,
            alignment,
            size,
            bold,
            color,
            latin,
          })
        )
      : [bodyPara("", { spacingAfter: 0, line: 240, alignment })];
  }

  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    verticalAlign,
    borders,
    margins,
    ...(colSpan ? { columnSpan: colSpan } : {}),
    ...(rowSpan ? { rowSpan } : {}),
    ...(fill ? { shading: { type: ShadingType.CLEAR, color: "auto", fill } } : {}),
    children,
  });
}

export function makeStyledTable(headers, rows, colWidths, opts = {}) {
  const totalWidth = colWidths.reduce((acc, w) => acc + w, 0);
  const {
    headerFill = COLORS.primary,
    headerTextColor = COLORS.white,
    headerSize = 17,
    bodySize = 16,
    zebra = true,
    headerAlign = AlignmentType.LEFT,
  } = opts;

  const tableRows = [];
  if (headers && headers.length > 0) {
    tableRows.push(
      new TableRow({
        tableHeader: true,
        cantSplit: true,
        children: headers.map((h, i) =>
          makeCell(h, colWidths[i], {
            fill: headerFill,
            color: headerTextColor,
            bold: true,
            size: headerSize,
            alignment: Array.isArray(headerAlign) ? headerAlign[i] : headerAlign,
            verticalAlign: VerticalAlign.CENTER,
            borders: {
              top: { style: BorderStyle.SINGLE, size: 6, color: headerFill },
              bottom: { style: BorderStyle.SINGLE, size: 8, color: headerFill },
              left: { style: BorderStyle.SINGLE, size: 4, color: "3B5B82" },
              right: { style: BorderStyle.SINGLE, size: 4, color: "3B5B82" },
            },
            margins: { top: 80, bottom: 80, left: 95, right: 95 },
          })
        ),
      })
    );
  }

  rows.forEach((rowCells, rowIdx) => {
    const isZebra = zebra && rowIdx % 2 === 1;
    const rowFill = isZebra ? COLORS.zebra : COLORS.white;
    tableRows.push(
      new TableRow({
        cantSplit: true,
        children: rowCells.map((cellSpec, colIdx) => {
          if (cellSpec instanceof TableCell) return cellSpec;
          if (
            cellSpec &&
            typeof cellSpec === "object" &&
            !Array.isArray(cellSpec) &&
            !(cellSpec instanceof Paragraph) &&
            "content" in cellSpec
          ) {
            return makeCell(cellSpec.content, colWidths[colIdx], {
              fill: cellSpec.fill ?? rowFill,
              size: cellSpec.size ?? bodySize,
              bold: cellSpec.bold ?? false,
              color: cellSpec.color ?? COLORS.text,
              latin: cellSpec.latin ?? FONT_LATIN_BODY,
              alignment: cellSpec.alignment ?? AlignmentType.LEFT,
              verticalAlign: cellSpec.verticalAlign ?? VerticalAlign.TOP,
            });
          }
          return makeCell(cellSpec, colWidths[colIdx], {
            fill: rowFill,
            size: bodySize,
          });
        }),
      })
    );
  });

  return new Table({
    width: { size: totalWidth, type: WidthType.DXA },
    columnWidths: colWidths,
    layout: TableLayoutType.FIXED,
    rows: tableRows,
  });
}

// ---------------------------------------------------------------------------
// Callout box (single-cell table with thick left accent bar)
// ---------------------------------------------------------------------------
export function makeCalloutBox(title, bodyParagraphs, opts = {}) {
  const {
    fill = COLORS.infoBg,
    borderColor = COLORS.infoBorder,
    titleColor = borderColor,
    width = CONTENT_WIDTH,
    cantSplit = true,
  } = opts;

  const children = [];
  if (title) {
    children.push(
      bodyPara([makeRun(title, { size: 18, bold: true, color: titleColor })], {
        spacingAfter: 50,
        line: 255,
      })
    );
  }
  const list = Array.isArray(bodyParagraphs) ? bodyParagraphs : [bodyParagraphs];
  for (const item of list) {
    if (item instanceof Paragraph) {
      children.push(item);
    } else if (typeof item === "string") {
      children.push(...multiLineParagraphs(item, { size: 17, spacingAfter: 35, line: 260 }));
    }
  }
  if (!children.length) {
    children.push(bodyPara("", { spacingAfter: 0 }));
  }

  return new Table({
    width: { size: width, type: WidthType.DXA },
    columnWidths: [width],
    layout: TableLayoutType.FIXED,
    rows: [
      new TableRow({
        cantSplit,
        children: [
          new TableCell({
            width: { size: width, type: WidthType.DXA },
            shading: { type: ShadingType.CLEAR, color: "auto", fill },
            borders: {
              top: { style: BorderStyle.SINGLE, size: 4, color: COLORS.border },
              bottom: { style: BorderStyle.SINGLE, size: 4, color: COLORS.border },
              right: { style: BorderStyle.SINGLE, size: 4, color: COLORS.border },
              left: { style: BorderStyle.SINGLE, size: 24, color: borderColor },
            },
            margins: { top: 90, bottom: 90, left: 150, right: 130 },
            children,
          }),
        ],
      }),
    ],
  });
}

// ---------------------------------------------------------------------------
// Syntax-segment Run builder & legend
// ---------------------------------------------------------------------------
export function buildSyntaxRuns(segments, fallbackEn = "", size = 19) {
  if (!Array.isArray(segments) || segments.length === 0) {
    return [makeEnglishRun(fallbackEn || "", { size, color: COLORS.text })];
  }
  return segments.map((seg) => {
    const role = seg?.role && SYNTAX_RUN_STYLES[seg.role] ? seg.role : "plain";
    const style = SYNTAX_RUN_STYLES[role];
    return makeEnglishRun(seg?.text ?? "", {
      size,
      bold: Boolean(style.bold),
      italics: Boolean(style.italics),
      color: style.color ?? COLORS.text,
      underline: style.underline,
      shading: style.shading,
    });
  });
}

export function buildSyntaxLegend() {
  const roles = [
    ["subject", "主语（粗体+粗下划线·深蓝）"],
    ["predicate", "谓语（粗体+单实线·深红）"],
    ["object", "宾语（虚下划线+浅蓝底）"],
    ["predicative", "表语（粗体+点下划线·青色）"],
    ["attribute", "定语（斜体+长虚线+灰底）"],
    ["adverbial", "状语（斜体+点划线+浅琥珀底）"],
    ["clause", "从句（波浪线+浅紫底）"],
    ["non_finite", "非谓语（双下划线+浅绿底）"],
    ["inversion", "倒装（粗斜体+双下划线+浅橙底）"],
    ["insertion", "插入语（纯斜体·浅灰）"],
    ["connector", "连接词（纯粗体+灰底·藏蓝）"],
  ];

  const runs = [makeRun("成分图例（彩印/黑白双区分）：", { size: 15, bold: true, color: COLORS.primary })];
  roles.forEach(([role, label], idx) => {
    const style = SYNTAX_RUN_STYLES[role];
    runs.push(
      makeRun(` ${label} `, {
        size: 14,
        bold: Boolean(style.bold),
        italics: Boolean(style.italics),
        color: style.color ?? COLORS.text,
        underline: style.underline,
        shading: style.shading,
      })
    );
    if (idx < roles.length - 1) {
      runs.push(makeRun(" ", { size: 14 }));
    }
  });

  return makeCalloutBox(
    null,
    [bodyPara(runs, { spacingAfter: 0, line: 270 })],
    {
      fill: COLORS.grayBg,
      borderColor: COLORS.secondary,
      cantSplit: true,
    }
  );
}

// ---------------------------------------------------------------------------
// PNG signature validation & IHDR dimension reader
// ---------------------------------------------------------------------------
const PNG_SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

export function readAndValidatePng(imagePath, maxWidthPx = MAX_IMAGE_WIDTH_PX, maxHeightPx = MAX_IMAGE_HEIGHT_PX) {
  const resolved = path.resolve(imagePath);
  if (!fs.existsSync(resolved) || !fs.statSync(resolved).isFile()) {
    throw new Error(`Missing writing prompt image: ${imagePath} (resolved: ${resolved})`);
  }

  const buffer = fs.readFileSync(resolved);
  if (buffer.length < 24) {
    throw new Error(
      `Invalid PNG image (file too short, ${buffer.length} bytes < 24): ${resolved}`
    );
  }
  if (!buffer.subarray(0, 8).equals(PNG_SIGNATURE)) {
    throw new Error(`Invalid PNG header signature (expected \\x89PNG\\r\\n\\x1a\\n): ${resolved}`);
  }
  const ihdrLen = buffer.readUInt32BE(8);
  const ihdrType = buffer.subarray(12, 16).toString("ascii");
  if (ihdrType !== "IHDR" || ihdrLen !== 13) {
    throw new Error(`Invalid PNG IHDR chunk (type=${ihdrType}, len=${ihdrLen}): ${resolved}`);
  }

  const width = buffer.readUInt32BE(16);
  const height = buffer.readUInt32BE(20);
  if (width === 0 || height === 0) {
    throw new Error(`Invalid PNG dimensions (${width}x${height}): ${resolved}`);
  }

  const scale = Math.min(1, maxWidthPx / width, maxHeightPx / height);
  const scaledWidth = Math.max(1, Math.round(width * scale));
  const scaledHeight = Math.max(1, Math.round(height * scale));

  return {
    resolved,
    buffer,
    width,
    height,
    scaledWidth,
    scaledHeight,
  };
}

export function buildPngImageParagraph(pngInfo, caption, altText) {
  const blocks = [];
  blocks.push(
    new Paragraph({
      alignment: AlignmentType.CENTER,
      keepNext: Boolean(caption || altText),
      spacing: { before: 80, after: 50 },
      children: [
        new ImageRun({
          type: "png",
          data: pngInfo.buffer,
          transformation: {
            width: pngInfo.scaledWidth,
            height: pngInfo.scaledHeight,
          },
          altText: {
            title: sanitizeInlineText(caption || "Writing prompt image"),
            description: sanitizeInlineText(altText || caption || "Writing prompt image"),
            name: path.basename(pngInfo.resolved),
          },
        }),
      ],
    })
  );

  if (caption) {
    blocks.push(
      bodyPara(
        [
          makeRun(`图：${caption}`, { size: 16, bold: true, color: COLORS.secondary }),
          makeRun(`（原图 ${pngInfo.width}×${pngInfo.height} px）`, {
            size: 14,
            color: COLORS.textMuted,
          }),
        ],
        { alignment: AlignmentType.CENTER, spacingAfter: altText ? 25 : 80, line: 230 }
      )
    );
  }
  if (altText) {
    blocks.push(
      bodyPara(
        [
          makeRun("图文说明：", { size: 15, bold: true, color: COLORS.textSoft }),
          makeEnglishRun(altText, { size: 15, italics: true, color: COLORS.textMuted }),
        ],
        { alignment: AlignmentType.CENTER, spacingAfter: 90, line: 235 }
      )
    );
  }
  return blocks;
}

// ---------------------------------------------------------------------------
// Grammar card renderer (reusable across single-year Appendix A & grammar-book)
// ---------------------------------------------------------------------------
export function renderGrammarCardBlocks(card, opts = {}) {
  const { indexLabel = null, aggregatedExamples = null } = opts;
  const blocks = [];

  const titlePrefix = indexLabel ? `${indexLabel} ` : "";
  blocks.push(
    h2(`${titlePrefix}${card.title}`, {
      badge: `${card.category} · ${card.id}`,
      before: 180,
      after: 65,
    })
  );

  // Formula box
  blocks.push(
    makeCalloutBox(
      "结构公式",
      [
        bodyPara([makeRun(card.formula, { size: 18, bold: true, color: COLORS.primary })], {
          spacingAfter: 0,
          line: 265,
        }),
      ],
      { fill: COLORS.infoBg, borderColor: COLORS.infoBorder }
    )
  );
  blocks.push(spacer(55));

  // Core rules
  if (Array.isArray(card.core_rules) && card.core_rules.length > 0) {
    blocks.push(h3("核心硬性规则", { before: 70, after: 35, color: COLORS.primary }));
    card.core_rules.forEach((rule, idx) => {
      blocks.push(
        bulletItem([makeRun(rule, { size: 17 })], {
          bulletChar: `${idx + 1}.`,
          bulletColor: COLORS.primary,
          spacingAfter: 35,
        })
      );
    });
  }

  // Pitfalls
  if (Array.isArray(card.pitfalls) && card.pitfalls.length > 0) {
    blocks.push(spacer(30));
    blocks.push(
      makeCalloutBox(
        "高频易错坑",
        card.pitfalls.map((p) =>
          bulletItem([makeRun(p, { size: 17, color: "7C2D12" })], {
            bulletChar: "⚠",
            bulletColor: COLORS.warnBorder,
            spacingAfter: 25,
          })
        ),
        { fill: COLORS.warnBg, borderColor: COLORS.warnBorder }
      )
    );
  }

  // Comparison table
  if (
    card.comparison_table &&
    Array.isArray(card.comparison_table.headers) &&
    card.comparison_table.headers.length > 0
  ) {
    blocks.push(h3("对比辨析表", { before: 85, after: 40, color: COLORS.secondary }));
    const headers = card.comparison_table.headers;
    const rows = Array.isArray(card.comparison_table.rows) ? card.comparison_table.rows : [];
    const widths = distributeWidths(
      headers.map((_, idx) => (idx === headers.length - 1 ? 1.8 : 1.0))
    );
    blocks.push(
      makeStyledTable(
        headers,
        rows.map((r) => headers.map((_, ci) => r?.[ci] ?? "")),
        widths,
        { headerSize: 16, bodySize: 15 }
      )
    );
  }

  // Mnemonic & summary tip
  blocks.push(spacer(45));
  blocks.push(
    makeCalloutBox(
      "记忆口诀与速记提醒",
      [
        bodyPara(
          [
            makeRun("口诀：", { size: 17, bold: true, color: COLORS.tipBorder }),
            makeRun(card.mnemonic, { size: 17, bold: true, color: "065F46" }),
          ],
          { spacingAfter: 35, line: 260 }
        ),
        bodyPara(
          [
            makeRun("速记：", { size: 16, bold: true, color: COLORS.secondary }),
            makeRun(card.summary_tip, { size: 16, color: COLORS.textSoft }),
          ],
          { spacingAfter: 0, line: 255 }
        ),
      ],
      { fill: COLORS.tipBg, borderColor: COLORS.tipBorder }
    )
  );

  // Mini exercises
  if (Array.isArray(card.mini_exercises) && card.mini_exercises.length > 0) {
    blocks.push(h3("即时小练习与参考答案", { before: 85, after: 40, color: COLORS.secondary }));
    card.mini_exercises.forEach((ex, idx) => {
      blocks.push(
        bodyPara(
          [
            makeRun(`练习 ${idx + 1}：`, { size: 17, bold: true, color: COLORS.primary }),
            makeRun(ex.prompt, { size: 17 }),
          ],
          { spacingAfter: 25, line: 260 }
        )
      );
      blocks.push(
        bodyPara(
          [
            makeRun("答案：", { size: 16, bold: true, color: COLORS.tipBorder }),
            makeRun(ex.answer, { size: 16, color: COLORS.text }),
            makeRun(`  解析：${ex.explanation}`, { size: 16, color: COLORS.textSoft }),
          ],
          { indent: { left: 200 }, spacingAfter: 45, line: 255 }
        )
      );
    });
  }

  // Aggregated real exam sentences (used by --mode grammar-book)
  if (Array.isArray(aggregatedExamples)) {
    blocks.push(
      h3(`关联真题长难句（共 ${aggregatedExamples.length} 句）`, {
        before: 95,
        after: 40,
        color: COLORS.primary,
      })
    );
    if (aggregatedExamples.length === 0) {
      blocks.push(
        bodyPara("当前数据目录暂无挂载该语法标签的真题例句。", {
          size: 16,
          italics: true,
          color: COLORS.textMuted,
          spacingAfter: 70,
        })
      );
    } else {
      for (const item of aggregatedExamples) {
        const cellLines = [
          bodyPara(
            [
              makeRun(`${item.year} 年`, { size: 16, bold: true, color: COLORS.primary }),
              makeRun(` · ${item.section_label} · `, { size: 15, color: COLORS.textSoft }),
              makeRun(item.sentence_id, { size: 15, color: COLORS.textMuted }),
              makeRun(`  [难度 ${"★".repeat(item.difficulty || 1)}]`, {
                size: 14,
                color: COLORS.amberBorder,
              }),
            ],
            { spacingAfter: 30, line: 245 }
          ),
          bodyPara(buildSyntaxRuns(item.syntax_segments, item.en, 17), {
            spacingAfter: 30,
            line: 265,
          }),
          bodyPara(
            [
              makeRun("精译：", { size: 16, bold: true, color: COLORS.secondary }),
              makeRun(item.zh || "", { size: 16, color: COLORS.text }),
            ],
            { spacingAfter: item.syntax_outline ? 25 : 0, line: 250 }
          ),
        ];
        if (item.syntax_outline) {
          cellLines.push(
            bodyPara(
              [
                makeRun("句法大纲：", { size: 15, bold: true, color: COLORS.purpleBorder }),
                makeRun(item.syntax_outline, { size: 15, color: COLORS.textSoft }),
              ],
              { spacingAfter: 0, line: 245 }
            )
          );
        }
        blocks.push(
          makeCalloutBox(null, cellLines, {
            fill: COLORS.zebra,
            borderColor: COLORS.primary,
          })
        );
        blocks.push(spacer(45));
      }
    }
  }

  return blocks;
}
