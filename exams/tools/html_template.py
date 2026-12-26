"""Self-contained HTML/CSS/JS templates for offline Kaoyan English I readers."""

from __future__ import annotations

import html
from typing import Any

# Shared CSS design tokens and base layout styles (zero external fonts or URLs).
_COMMON_CSS = r"""
:root {
  --font-sans: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", system-ui, -apple-system, sans-serif;
  --font-serif: "Georgia", "Palatino Linotype", "Book Antiqua", "Cambria", "Times New Roman", "Microsoft YaHei", serif;
  --font-mono: "Cascadia Code", "Consolas", "SFMono-Regular", Menlo, monospace;

  --bg: #f6f2ea;
  --bg-elev: #fffdf8;
  --bg-soft: #efe9dc;
  --bg-muted: #e7dfd0;
  --text: #202421;
  --text-soft: #545b56;
  --text-faint: #787e79;
  --border: #ddd3c2;
  --border-strong: #c8bba4;

  --primary: #25547a;
  --primary-soft: #e3edf5;
  --primary-hover: #1b3f5c;
  --accent: #a85d1a;
  --accent-soft: #f9ecdd;
  --success: #246b48;
  --success-soft: #e2f2e9;
  --danger: #a83232;
  --danger-soft: #fae4e4;
  --warning: #8f6100;
  --warning-bg: #fff3d1;
  --warning-border: #e5c66b;

  /* Syntax colors (light) */
  --syn-subject: #1d4e89;
  --syn-subject-bg: rgba(29, 78, 137, 0.11);
  --syn-predicate: #9e2a2b;
  --syn-predicate-bg: rgba(158, 42, 43, 0.11);
  --syn-object: #1b6b63;
  --syn-object-bg: rgba(27, 107, 99, 0.11);
  --syn-predicative: #6a3d7b;
  --syn-predicative-bg: rgba(106, 61, 123, 0.11);
  --syn-inversion: #9c4a12;
  --syn-inversion-bg: rgba(156, 74, 18, 0.13);
  --syn-attribute: #48549a;
  --syn-attribute-bg: rgba(72, 84, 154, 0.09);
  --syn-adverbial: #4c6b22;
  --syn-adverbial-bg: rgba(76, 107, 34, 0.09);
  --syn-clause: #26607d;
  --syn-clause-bg: rgba(38, 96, 125, 0.09);
  --syn-nonfinite: #8c3a67;
  --syn-nonfinite-bg: rgba(140, 58, 103, 0.09);
  --syn-insertion: #615b52;
  --syn-insertion-bg: rgba(97, 91, 82, 0.10);
  --syn-connector: #a05a00;
  --syn-connector-bg: rgba(196, 122, 18, 0.16);

  --shadow-sm: 0 1px 3px rgba(32, 36, 33, 0.07);
  --shadow-md: 0 6px 20px rgba(32, 36, 33, 0.11);
  --shadow-lg: 0 12px 36px rgba(32, 36, 33, 0.18);
  --radius: 10px;
  --radius-sm: 6px;
}

[data-theme="dark"] {
  --bg: #15191c;
  --bg-elev: #1d2328;
  --bg-soft: #252c32;
  --bg-muted: #2f3840;
  --text: #e7e2d7;
  --text-soft: #b6b1a5;
  --text-faint: #8c877c;
  --border: #323c44;
  --border-strong: #46535e;

  --primary: #6ea8d6;
  --primary-soft: rgba(110, 168, 214, 0.16);
  --primary-hover: #90bfe6;
  --accent: #e09a52;
  --accent-soft: rgba(224, 154, 82, 0.16);
  --success: #64be8e;
  --success-soft: rgba(100, 190, 142, 0.15);
  --danger: #e47b7b;
  --danger-soft: rgba(228, 123, 123, 0.15);
  --warning: #ecc767;
  --warning-bg: rgba(236, 199, 103, 0.14);
  --warning-border: rgba(236, 199, 103, 0.35);

  --syn-subject: #7bb4f0;
  --syn-subject-bg: rgba(123, 180, 240, 0.16);
  --syn-predicate: #f08a84;
  --syn-predicate-bg: rgba(240, 138, 132, 0.16);
  --syn-object: #6cc9be;
  --syn-object-bg: rgba(108, 201, 190, 0.16);
  --syn-predicative: #c79de0;
  --syn-predicative-bg: rgba(199, 157, 224, 0.16);
  --syn-inversion: #f0a867;
  --syn-inversion-bg: rgba(240, 168, 103, 0.18);
  --syn-attribute: #9ba7eb;
  --syn-attribute-bg: rgba(155, 167, 235, 0.14);
  --syn-adverbial: #a3c96e;
  --syn-adverbial-bg: rgba(163, 201, 110, 0.14);
  --syn-clause: #78bddb;
  --syn-clause-bg: rgba(120, 189, 219, 0.14);
  --syn-nonfinite: #e095bd;
  --syn-nonfinite-bg: rgba(224, 149, 189, 0.14);
  --syn-insertion: #b8b0a2;
  --syn-insertion-bg: rgba(184, 176, 162, 0.14);
  --syn-connector: #e8b85c;
  --syn-connector-bg: rgba(232, 184, 92, 0.18);

  --shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.3);
  --shadow-md: 0 8px 24px rgba(0, 0, 0, 0.42);
  --shadow-lg: 0 16px 40px rgba(0, 0, 0, 0.55);
}

*, *::before, *::after {
  box-sizing: border-box;
}

html {
  scroll-behavior: smooth;
  font-size: 16px;
}

body {
  margin: 0;
  font-family: var(--font-sans);
  background: var(--bg);
  color: var(--text);
  line-height: 1.65;
  -webkit-font-smoothing: antialiased;
}

a {
  color: var(--primary);
  text-decoration: none;
}

a:hover {
  text-decoration: underline;
}

button, input, select {
  font-family: inherit;
  color: inherit;
}

button {
  cursor: pointer;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

.btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  border: 1px solid var(--border);
  background: var(--bg-elev);
  color: var(--text);
  border-radius: var(--radius-sm);
  padding: 0.35rem 0.7rem;
  font-size: 0.85rem;
  line-height: 1.3;
  transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}

.btn:hover {
  border-color: var(--border-strong);
  background: var(--bg-soft);
}

.btn.active,
.btn-primary {
  background: var(--primary);
  border-color: var(--primary);
  color: #fff;
}

[data-theme="dark"] .btn.active,
[data-theme="dark"] .btn-primary {
  color: #10161b;
}

.btn-primary:hover {
  background: var(--primary-hover);
  border-color: var(--primary-hover);
}

.btn-sm {
  padding: 0.22rem 0.55rem;
  font-size: 0.78rem;
}

.seg-group {
  display: inline-flex;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 2px;
  gap: 2px;
}

.seg-btn {
  border: 0;
  background: transparent;
  color: var(--text-soft);
  font-size: 0.8rem;
  padding: 0.26rem 0.6rem;
  border-radius: 4px;
  white-space: nowrap;
  transition: background 0.15s ease, color 0.15s ease;
}

.seg-btn:hover {
  color: var(--text);
}

.seg-btn.active {
  background: var(--bg-elev);
  color: var(--primary);
  font-weight: 600;
  box-shadow: var(--shadow-sm);
}

.chip {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.16rem 0.55rem;
  border-radius: 999px;
  font-size: 0.76rem;
  line-height: 1.4;
  border: 1px solid var(--border);
  background: var(--bg-soft);
  color: var(--text-soft);
  white-space: nowrap;
}

.chip-primary {
  background: var(--primary-soft);
  border-color: transparent;
  color: var(--primary);
  font-weight: 600;
}

.chip-accent {
  background: var(--accent-soft);
  border-color: transparent;
  color: var(--accent);
  font-weight: 600;
}

.chip-success {
  background: var(--success-soft);
  border-color: transparent;
  color: var(--success);
  font-weight: 600;
}

.chip-danger {
  background: var(--danger-soft);
  border-color: transparent;
  color: var(--danger);
  font-weight: 600;
}

.chip-warning {
  background: var(--warning-bg);
  border-color: var(--warning-border);
  color: var(--warning);
  font-weight: 600;
}

.chip-btn {
  cursor: pointer;
  transition: background 0.15s ease, border-color 0.15s ease, transform 0.1s ease;
}

.chip-btn:hover {
  border-color: var(--primary);
  color: var(--primary);
}

.chip-btn.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #fff;
}

[data-theme="dark"] .chip-btn.active {
  color: #10161b;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 40;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
  padding: 0.6rem 1rem;
  background: var(--bg-elev);
  border-bottom: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}

.topbar-left, .topbar-right {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  flex-wrap: wrap;
}

.brand-link {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-weight: 700;
  font-size: 0.92rem;
  color: var(--primary);
  padding: 0.25rem 0.45rem;
  border-radius: var(--radius-sm);
}

.brand-link:hover {
  background: var(--primary-soft);
  text-decoration: none;
}

.draft-banner {
  background: var(--warning-bg);
  border: 1px solid var(--warning-border);
  color: var(--warning);
  border-radius: var(--radius);
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
  font-size: 0.9rem;
  font-weight: 600;
}

.empty-state {
  padding: 1.5rem;
  text-align: center;
  color: var(--text-faint);
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius);
  background: var(--bg-soft);
  font-size: 0.9rem;
}

.toast {
  position: fixed;
  bottom: 1.2rem;
  left: 50%;
  transform: translateX(-50%) translateY(20px);
  background: var(--text);
  color: var(--bg-elev);
  padding: 0.45rem 0.95rem;
  border-radius: 999px;
  font-size: 0.84rem;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s ease, transform 0.2s ease;
  z-index: 120;
  box-shadow: var(--shadow-md);
}

.toast.show {
  opacity: 1;
  transform: translateX(-50%) translateY(0);
}

@media (max-width: 720px) {
  .topbar {
    padding: 0.5rem 0.7rem;
  }
}
"""

_EXAM_CSS = r"""
.exam-layout {
  display: grid;
  grid-template-columns: 265px minmax(0, 1fr);
  min-height: calc(100vh - 58px);
}

.sidebar {
  position: sticky;
  top: 56px;
  height: calc(100vh - 56px);
  overflow-y: auto;
  padding: 1rem 0.85rem 2rem;
  border-right: 1px solid var(--border);
  background: var(--bg-elev);
}

.sidebar-toggle-btn {
  display: none;
}

.sidebar-title {
  font-size: 0.78rem;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--text-faint);
  margin: 0.9rem 0 0.45rem;
  font-weight: 700;
}

.progress-card {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.65rem 0.75rem;
  margin-bottom: 0.75rem;
}

.progress-bar-track {
  height: 7px;
  border-radius: 999px;
  background: var(--bg-muted);
  overflow: hidden;
  margin-top: 0.4rem;
}

.progress-bar-fill {
  height: 100%;
  background: var(--primary);
  border-radius: 999px;
  transition: width 0.25s ease;
}

.stats-row {
  display: flex;
  justify-content: space-between;
  font-size: 0.8rem;
  color: var(--text-soft);
  margin-top: 0.35rem;
}

.toc-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.toc-item {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.4rem 0.45rem;
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  transition: background 0.12s ease;
}

.toc-item:hover {
  background: var(--bg-soft);
}

.toc-item input[type="checkbox"] {
  accent-color: var(--primary);
  width: 15px;
  height: 15px;
  cursor: pointer;
  flex-shrink: 0;
}

.toc-link {
  flex: 1;
  min-width: 0;
  font-size: 0.84rem;
  color: var(--text);
  display: flex;
  flex-direction: column;
}

.toc-link:hover {
  text-decoration: none;
  color: var(--primary);
}

.toc-meta {
  font-size: 0.72rem;
  color: var(--text-faint);
}

.grammar-mini-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
}

.exam-main {
  padding: 1.25rem 1.8rem 4rem;
  max-width: 980px;
  width: 100%;
  margin: 0 auto;
}

.exam-hero {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.25rem 1.4rem;
  margin-bottom: 1rem;
  box-shadow: var(--shadow-sm);
}

.exam-hero h1 {
  margin: 0 0 0.45rem;
  font-size: 1.38rem;
  line-height: 1.35;
}

.hero-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  align-items: center;
}

.syntax-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 0.38rem 0.55rem;
  align-items: center;
  padding: 0.6rem 0.85rem;
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  margin-bottom: 1rem;
  font-size: 0.76rem;
}

.syntax-legend.hidden {
  display: none;
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
}

.legend-swatch {
  width: 11px;
  height: 11px;
  border-radius: 3px;
  display: inline-block;
}

.section-card {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.25rem 1.35rem;
  margin-bottom: 1.35rem;
  box-shadow: var(--shadow-sm);
}

.section-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.6rem;
  border-bottom: 1px solid var(--border);
  padding-bottom: 0.75rem;
  margin-bottom: 0.9rem;
}

.section-header h2 {
  margin: 0;
  font-size: 1.15rem;
  color: var(--primary);
}

.section-subtitle {
  margin: 0.25rem 0 0;
  font-size: 0.95rem;
  font-family: var(--font-serif);
  font-weight: 700;
  color: var(--text);
}

.directions-box {
  font-family: var(--font-serif);
  font-size: 0.9rem;
  color: var(--text-soft);
  background: var(--bg-soft);
  border-left: 3px solid var(--border-strong);
  padding: 0.55rem 0.8rem;
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  margin-bottom: 0.95rem;
}

.section-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.85rem;
}

.paragraph-block {
  margin-bottom: 1rem;
  padding: 0.75rem 0.85rem;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
}

.paragraph-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem;
  margin-bottom: 0.55rem;
  font-size: 0.8rem;
  color: var(--text-soft);
}

.sentence-card {
  padding: 0.65rem 0.75rem;
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  margin-bottom: 0.55rem;
  background: var(--bg-elev);
  transition: border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease;
}

.sentence-card:last-child {
  margin-bottom: 0;
}

.sentence-card.is-complex {
  border-left: 3px solid var(--accent);
}

.sentence-card.evidence-hit {
  border-color: var(--accent);
  background: var(--accent-soft);
  box-shadow: 0 0 0 2px rgba(168, 93, 26, 0.22);
}

.sentence-card.pulse-highlight {
  animation: pulseHighlight 1.6s ease;
}

@keyframes pulseHighlight {
  0% { box-shadow: 0 0 0 0 rgba(37, 84, 122, 0.55); border-color: var(--primary); }
  50% { box-shadow: 0 0 0 7px rgba(37, 84, 122, 0.14); border-color: var(--primary); }
  100% { box-shadow: 0 0 0 0 rgba(37, 84, 122, 0); }
}

.sentence-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
  margin-bottom: 0.35rem;
  font-size: 0.75rem;
  color: var(--text-faint);
}

.sentence-id {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-faint);
}

.stars {
  color: var(--accent);
  letter-spacing: 0.05em;
  font-size: 0.76rem;
}

.sentence-en {
  font-family: var(--font-serif);
  font-size: 1.04rem;
  line-height: 1.92;
  color: var(--text);
  word-wrap: break-word;
}

.sentence-zh {
  margin-top: 0.42rem;
  padding-top: 0.35rem;
  border-top: 1px dashed var(--border);
  font-size: 0.9rem;
  color: var(--text-soft);
}

.sentence-detail {
  margin-top: 0.5rem;
  padding: 0.65rem 0.8rem;
  background: var(--bg-soft);
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  font-size: 0.85rem;
}

.sentence-detail.hidden,
.sentence-zh.hidden {
  display: none;
}

.detail-row {
  margin-bottom: 0.45rem;
}

.detail-row:last-child {
  margin-bottom: 0;
}

.detail-label {
  font-weight: 700;
  color: var(--primary);
  margin-right: 0.35rem;
}

.syntax-outline-box {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.45rem 0.6rem;
  margin-top: 0.2rem;
  white-space: pre-wrap;
  line-height: 1.55;
}

.grammar-notes-list {
  margin: 0.2rem 0 0 1.15rem;
  padding: 0;
}

.grammar-notes-list li {
  margin-bottom: 0.22rem;
}

/* Syntax segments */
.syn-seg {
  border-radius: 3px;
  padding: 0.04rem 0.08rem;
  transition: opacity 0.15s ease, background 0.15s ease;
}

.syn-mode-backbone .syn-secondary {
  opacity: 0.46;
}

.syn-mode-backbone .syn-subject,
.syn-mode-full .syn-subject {
  background: var(--syn-subject-bg);
  border-bottom: 2px solid var(--syn-subject);
}

.syn-mode-backbone .syn-predicate,
.syn-mode-full .syn-predicate {
  background: var(--syn-predicate-bg);
  border-bottom: 2px solid var(--syn-predicate);
  font-weight: 600;
}

.syn-mode-backbone .syn-object,
.syn-mode-full .syn-object {
  background: var(--syn-object-bg);
  border-bottom: 2px solid var(--syn-object);
}

.syn-mode-backbone .syn-predicative,
.syn-mode-full .syn-predicative {
  background: var(--syn-predicative-bg);
  border-bottom: 2px solid var(--syn-predicative);
}

.syn-mode-backbone .syn-inversion,
.syn-mode-full .syn-inversion {
  background: var(--syn-inversion-bg);
  border-bottom: 2px solid var(--syn-inversion);
  font-weight: 600;
}

.syn-mode-full .syn-attribute {
  background: var(--syn-attribute-bg);
  border-bottom: 1.5px dashed var(--syn-attribute);
}

.syn-mode-full .syn-adverbial {
  background: var(--syn-adverbial-bg);
  border-bottom: 1.5px dashed var(--syn-adverbial);
}

.syn-mode-full .syn-clause {
  background: var(--syn-clause-bg);
  border-bottom: 1.5px solid var(--syn-clause);
}

.syn-mode-full .syn-non_finite {
  background: var(--syn-nonfinite-bg);
  border-bottom: 1.5px dotted var(--syn-nonfinite);
}

.syn-mode-full .syn-insertion {
  background: var(--syn-insertion-bg);
  border-bottom: 1.5px dotted var(--syn-insertion);
}

.syn-mode-full .syn-connector {
  background: var(--syn-connector-bg);
  border-bottom: 1.5px solid var(--syn-connector);
  font-weight: 600;
}

/* Interactive cloze blanks */
.cloze-blank {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 2.35rem;
  padding: 0 0.4rem;
  margin: 0 0.1rem;
  border: 1px solid var(--primary);
  border-bottom-width: 2px;
  border-radius: 4px;
  background: var(--primary-soft);
  color: var(--primary);
  font-family: var(--font-sans);
  font-size: 0.84rem;
  font-weight: 700;
  line-height: 1.45;
  vertical-align: baseline;
}

.cloze-blank.answered-ok {
  border-color: var(--success);
  background: var(--success-soft);
  color: var(--success);
}

.cloze-blank.answered-bad {
  border-color: var(--danger);
  background: var(--danger-soft);
  color: var(--danger);
}

/* Interactive vocab hit */
.vocab-hit {
  display: inline;
  border: 0;
  padding: 0 1px;
  margin: 0;
  background: transparent;
  font: inherit;
  color: inherit;
  border-bottom: 1.5px dotted var(--primary);
  border-radius: 2px;
  cursor: pointer;
}

.vocab-hit:hover,
.vocab-hit:focus {
  background: var(--primary-soft);
  outline: none;
}

.vocab-hit.cat-rare_meaning {
  border-bottom-color: var(--accent);
  border-bottom-style: solid;
  background: rgba(168, 93, 26, 0.08);
}

.vocab-hit.cat-collocation {
  border-bottom-color: var(--syn-object);
}

.vocab-hit.cat-confusable {
  border-bottom-color: var(--danger);
}

/* Questions */
.questions-wrap {
  margin-top: 1.15rem;
  padding-top: 0.9rem;
  border-top: 1px solid var(--border);
}

.question-card {
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.85rem 1rem;
  margin-bottom: 0.85rem;
  background: var(--bg);
}

.question-card.pulse-highlight {
  animation: pulseHighlight 1.6s ease;
}

.question-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem;
  margin-bottom: 0.45rem;
}

.qno-badge {
  font-weight: 800;
  font-size: 0.84rem;
  color: #fff;
  background: var(--primary);
  padding: 0.14rem 0.5rem;
  border-radius: 4px;
}

[data-theme="dark"] .qno-badge {
  color: #10161b;
}

.question-stem {
  font-family: var(--font-serif);
  font-size: 0.98rem;
  font-weight: 700;
  margin: 0.25rem 0;
}

.question-stem-zh {
  font-size: 0.85rem;
  color: var(--text-soft);
  margin: 0 0 0.6rem;
}

.options-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 0.45rem;
}

.option-btn {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
  text-align: left;
  border: 1px solid var(--border);
  background: var(--bg-elev);
  border-radius: var(--radius-sm);
  padding: 0.52rem 0.68rem;
  font-size: 0.88rem;
  line-height: 1.45;
  transition: border-color 0.15s ease, background 0.15s ease;
}

.option-btn:hover {
  border-color: var(--primary);
  background: var(--primary-soft);
}

.option-btn.selected {
  border-color: var(--primary);
  box-shadow: 0 0 0 1px var(--primary);
}

.option-btn.correct {
  border-color: var(--success);
  background: var(--success-soft);
}

.option-btn.wrong {
  border-color: var(--danger);
  background: var(--danger-soft);
}

.opt-key {
  font-weight: 700;
  color: var(--primary);
  flex-shrink: 0;
}

.option-btn.correct .opt-key { color: var(--success); }
.option-btn.wrong .opt-key { color: var(--danger); }

.question-analysis {
  margin-top: 0.7rem;
  padding: 0.7rem 0.85rem;
  border-radius: var(--radius-sm);
  background: var(--bg-elev);
  border: 1px solid var(--border);
  font-size: 0.84rem;
}

.question-analysis.hidden {
  display: none;
}

.paraphrase-box {
  background: var(--primary-soft);
  border-left: 3px solid var(--primary);
  padding: 0.4rem 0.65rem;
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  margin-bottom: 0.55rem;
  font-size: 0.84rem;
}

.opt-analysis-list {
  margin: 0.45rem 0 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.opt-analysis-item {
  padding: 0.35rem 0.5rem;
  border-radius: 4px;
  background: var(--bg-soft);
}

.opt-analysis-item.is-right {
  border-left: 3px solid var(--success);
}

.opt-analysis-item.is-distractor {
  border-left: 3px solid var(--border-strong);
}

.solution-steps {
  margin: 0.4rem 0 0 1.2rem;
  padding: 0;
}

/* Translation */
.translation-card {
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.9rem 1rem;
  margin-bottom: 0.9rem;
  background: var(--bg);
}

.underlined-en {
  font-family: var(--font-serif);
  font-size: 1rem;
  text-decoration: underline;
  text-decoration-color: var(--accent);
  text-underline-offset: 4px;
  line-height: 1.85;
  margin: 0.4rem 0 0.65rem;
}

.data-table-wrap {
  overflow-x: auto;
  margin: 0.5rem 0;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.83rem;
  background: var(--bg-elev);
}

.data-table th, .data-table td {
  border: 1px solid var(--border);
  padding: 0.42rem 0.58rem;
  text-align: left;
  vertical-align: top;
}

.data-table th {
  background: var(--bg-soft);
  font-weight: 700;
  color: var(--text);
}

.trans-compare {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 0.6rem;
  margin: 0.6rem 0;
}

.trans-box {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.55rem 0.72rem;
  font-size: 0.86rem;
}

/* Writing */
.writing-images {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 0.85rem;
  margin: 0.75rem 0;
}

.writing-figure {
  margin: 0;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.6rem;
  text-align: center;
}

.writing-figure img {
  max-width: 100%;
  height: auto;
  border-radius: 4px;
  border: 1px solid var(--border);
  background: #fff;
}

.writing-figure figcaption {
  font-size: 0.8rem;
  color: var(--text-soft);
  margin-top: 0.35rem;
}

.writing-alt {
  font-size: 0.78rem;
  color: var(--text-faint);
  text-align: left;
  background: var(--bg-elev);
  padding: 0.4rem 0.55rem;
  border-radius: 4px;
  margin-top: 0.4rem;
}

.writing-analysis-box {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.8rem 0.95rem;
  margin: 0.75rem 0;
  font-size: 0.88rem;
}

.essay-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.95rem 1.05rem;
  margin-top: 0.8rem;
}

.essay-para {
  padding: 0.58rem 0.72rem;
  background: var(--bg-elev);
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  margin-bottom: 0.55rem;
}

.essay-para-en {
  font-family: var(--font-serif);
  font-size: 1rem;
  line-height: 1.82;
}

.essay-para-zh {
  font-size: 0.86rem;
  color: var(--text-soft);
  margin-top: 0.3rem;
}

.essay-hl {
  background: rgba(224, 154, 82, 0.28);
  border-bottom: 2px solid var(--accent);
  border-radius: 3px;
  padding: 0 2px;
}

.essay-frame-note {
  margin-top: 0.35rem;
  font-family: var(--font-mono);
  font-size: 0.76rem;
  color: var(--primary);
  background: var(--primary-soft);
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
}

/* Vocab Panel */
.vocab-toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  align-items: center;
  margin-bottom: 0.8rem;
}

.search-input {
  flex: 1;
  min-width: 190px;
  padding: 0.42rem 0.7rem;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg);
  font-size: 0.88rem;
}

.search-input:focus {
  outline: none;
  border-color: var(--primary);
}

.vocab-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(265px, 1fr));
  gap: 0.65rem;
}

.vocab-card {
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.68rem 0.8rem;
  background: var(--bg);
  font-size: 0.84rem;
}

.vocab-card-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.35rem;
  margin-bottom: 0.28rem;
}

.vocab-headword {
  font-family: var(--font-serif);
  font-weight: 700;
  font-size: 1rem;
  color: var(--primary);
}

/* Popover */
.vocab-popover {
  position: fixed;
  z-index: 90;
  width: min(330px, calc(100vw - 24px));
  background: var(--bg-elev);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius);
  box-shadow: var(--shadow-lg);
  padding: 0.78rem 0.9rem;
  font-size: 0.84rem;
}

.vocab-popover.hidden {
  display: none;
}

.popover-close {
  border: 0;
  background: transparent;
  color: var(--text-faint);
  font-size: 1.05rem;
  line-height: 1;
  padding: 0 0.2rem;
}

/* Right Grammar Drawer */
.drawer-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 20, 22, 0.42);
  z-index: 95;
}

.drawer-backdrop.hidden {
  display: none;
}

.grammar-drawer {
  position: fixed;
  top: 0;
  right: 0;
  width: min(490px, 95vw);
  height: 100vh;
  background: var(--bg-elev);
  border-left: 1px solid var(--border);
  box-shadow: var(--shadow-lg);
  z-index: 100;
  display: flex;
  flex-direction: column;
  transform: translateX(0);
  transition: transform 0.22s ease;
}

.grammar-drawer.hidden {
  transform: translateX(100%);
  pointer-events: none;
}

.drawer-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.6rem;
  padding: 0.95rem 1.1rem;
  border-bottom: 1px solid var(--border);
}

.drawer-body {
  flex: 1;
  overflow-y: auto;
  padding: 1rem 1.1rem 2rem;
  font-size: 0.88rem;
}

.formula-box {
  font-family: var(--font-mono);
  font-size: 0.82rem;
  background: var(--primary-soft);
  color: var(--primary);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.55rem 0.72rem;
  margin: 0.4rem 0 0.8rem;
  line-height: 1.55;
}

.mnemonic-box {
  background: var(--accent-soft);
  border-left: 3px solid var(--accent);
  padding: 0.55rem 0.75rem;
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  margin: 0.6rem 0;
  font-weight: 600;
}

.mini-ex-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.65rem 0.78rem;
  margin-bottom: 0.55rem;
}

.mini-ex-answer {
  margin-top: 0.45rem;
  padding-top: 0.45rem;
  border-top: 1px dashed var(--border);
  color: var(--text-soft);
}

.mini-ex-answer.hidden {
  display: none;
}

.hidden {
  display: none !important;
}

@media (max-width: 900px) {
  .exam-layout {
    grid-template-columns: 1fr;
  }
  .sidebar-toggle-btn {
    display: inline-flex;
  }
  .sidebar {
    position: fixed;
    top: 56px;
    left: 0;
    width: min(290px, 85vw);
    z-index: 60;
    box-shadow: var(--shadow-lg);
    transform: translateX(-105%);
    transition: transform 0.2s ease;
  }
  .sidebar.open {
    transform: translateX(0);
  }
  .exam-main {
    padding: 0.9rem 0.85rem 3.5rem;
  }
}
"""

_INDEX_CSS = r"""
.index-main {
  max-width: 1180px;
  margin: 0 auto;
  padding: 1.4rem 1.2rem 4rem;
}

.index-hero {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.4rem 1.5rem;
  margin-bottom: 1.2rem;
  box-shadow: var(--shadow-sm);
}

.index-hero h1 {
  margin: 0 0 0.4rem;
  font-size: 1.55rem;
}

.index-hero p {
  margin: 0;
  color: var(--text-soft);
  font-size: 0.92rem;
}

.hero-stats {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
  margin-top: 0.9rem;
}

.stat-pill {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.42rem 0.8rem;
  font-size: 0.84rem;
}

.stat-pill strong {
  color: var(--primary);
  font-size: 1.05rem;
  margin-right: 0.2rem;
}

.index-section {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.2rem 1.35rem;
  margin-bottom: 1.35rem;
  box-shadow: var(--shadow-sm);
}

.index-section h2 {
  margin: 0 0 0.25rem;
  font-size: 1.2rem;
  color: var(--primary);
}

.section-desc {
  margin: 0 0 0.95rem;
  font-size: 0.85rem;
  color: var(--text-soft);
}

.year-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
  gap: 0.7rem;
}

.year-card {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  padding: 0.85rem 0.9rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--text);
  transition: transform 0.14s ease, border-color 0.14s ease, box-shadow 0.14s ease;
}

.year-card.completed {
  background: var(--bg-elev);
  border-color: var(--border-strong);
}

.year-card.completed:hover {
  text-decoration: none;
  border-color: var(--primary);
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
}

.year-card.pending {
  opacity: 0.65;
  border-style: dashed;
  cursor: default;
}

.year-num {
  font-size: 1.3rem;
  font-weight: 800;
  color: var(--primary);
  line-height: 1.1;
}

.year-card.pending .year-num {
  color: var(--text-faint);
}

.year-stats {
  font-size: 0.76rem;
  color: var(--text-soft);
  display: flex;
  flex-wrap: wrap;
  gap: 0.2rem 0.55rem;
}

.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.42rem;
  align-items: center;
  margin-bottom: 0.9rem;
}

.search-input {
  flex: 1;
  min-width: 210px;
  padding: 0.45rem 0.75rem;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg);
  font-size: 0.88rem;
}

.grammar-browser-layout {
  display: grid;
  grid-template-columns: minmax(260px, 340px) minmax(0, 1fr);
  gap: 0.9rem;
  align-items: start;
}

.grammar-list {
  display: flex;
  flex-direction: column;
  gap: 0.42rem;
  max-height: 580px;
  overflow-y: auto;
  padding-right: 0.25rem;
}

.grammar-list-item {
  text-align: left;
  border: 1px solid var(--border);
  background: var(--bg);
  border-radius: var(--radius-sm);
  padding: 0.58rem 0.72rem;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.grammar-list-item:hover {
  border-color: var(--primary);
}

.grammar-list-item.active {
  background: var(--primary-soft);
  border-color: var(--primary);
}

.grammar-detail-panel {
  border: 1px solid var(--border);
  background: var(--bg);
  border-radius: var(--radius-sm);
  padding: 1rem 1.1rem;
  font-size: 0.88rem;
}

.formula-box {
  font-family: var(--font-mono);
  font-size: 0.82rem;
  background: var(--primary-soft);
  color: var(--primary);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.55rem 0.72rem;
  margin: 0.4rem 0 0.75rem;
}

.mnemonic-box {
  background: var(--accent-soft);
  border-left: 3px solid var(--accent);
  padding: 0.55rem 0.75rem;
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  margin: 0.6rem 0;
  font-weight: 600;
}

.data-table-wrap {
  overflow-x: auto;
  margin: 0.55rem 0;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.82rem;
  background: var(--bg-elev);
}

.data-table th, .data-table td {
  border: 1px solid var(--border);
  padding: 0.4rem 0.55rem;
  text-align: left;
  vertical-align: top;
}

.data-table th {
  background: var(--bg-soft);
}

.mini-ex-card {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.62rem 0.75rem;
  margin-bottom: 0.5rem;
}

.mini-ex-answer {
  margin-top: 0.42rem;
  padding-top: 0.42rem;
  border-top: 1px dashed var(--border);
  color: var(--text-soft);
}

.example-sent-card {
  background: var(--bg-elev);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.6rem 0.75rem;
  margin-bottom: 0.45rem;
}

.example-sent-en {
  font-family: var(--font-serif);
  font-size: 0.94rem;
  line-height: 1.65;
  margin: 0.28rem 0;
}

.vocab-results {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
  gap: 0.7rem;
}

.vocab-index-card {
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg);
  padding: 0.75rem 0.88rem;
  font-size: 0.84rem;
}

.vocab-index-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: baseline;
  gap: 0.35rem;
  margin-bottom: 0.28rem;
}

.vocab-headword {
  font-family: var(--font-serif);
  font-size: 1.03rem;
  font-weight: 700;
  color: var(--primary);
}

.vocab-sample {
  margin-top: 0.42rem;
  padding-top: 0.38rem;
  border-top: 1px dashed var(--border);
  font-size: 0.8rem;
  color: var(--text-soft);
}

.vocab-sample-en {
  font-family: var(--font-serif);
  color: var(--text);
}

.hidden {
  display: none !important;
}

@media (max-width: 820px) {
  .grammar-browser-layout {
    grid-template-columns: 1fr;
  }
  .grammar-list {
    max-height: 260px;
  }
}
"""

_EXAM_JS = r"""
(function () {
  "use strict";

  const DATA_EL = document.getElementById("exam-data");
  if (!DATA_EL) return;
  const PAYLOAD = JSON.parse(DATA_EL.textContent);
  const EXAM = PAYLOAD.exam;
  const GRAMMAR_CARDS = PAYLOAD.grammarCards || [];
  const IMAGE_MAP = PAYLOAD.imageMap || {};
  const IS_DRAFT_MISSING = Boolean(PAYLOAD.isDraftMissingAnswers);
  const YEAR = EXAM.year;
  const STORAGE_KEY = "kaoyan_en1_" + YEAR + "_state";

  const SYNTAX_LABELS = {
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
    plain: "普通"
  };

  const BACKBONE_ROLES = new Set(["subject", "predicate", "object", "predicative", "inversion"]);

  const ERROR_LABELS = {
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
    misplaced_cohesion: "衔接错位"
  };

  const VOCAB_CAT_LABELS = {
    rare_meaning: "熟词僻义",
    collocation: "固定搭配",
    confusable: "易混辨析",
    exam_core: "核心词",
    writing_phrase: "写作亮点"
  };

  const SECTION_TYPE_LABELS = {
    cloze: "完形填空",
    reading_a: "传统阅读",
    reading_b_new_type: "新题型",
    translation: "英译汉",
    writing_a: "应用文写作",
    writing_b: "大作文写作",
    other: "其他"
  };

  const grammarMap = {};
  for (const card of GRAMMAR_CARDS) {
    grammarMap[card.id] = card;
  }

  const vocabMap = {};
  for (const v of EXAM.vocab || []) {
    vocabMap[v.id] = v;
  }

  const questionMap = {};
  for (const sec of EXAM.sections || []) {
    for (const q of sec.questions || []) {
      questionMap[q.question_no] = q;
    }
  }

  function escapeHtml(val) {
    return String(val === null || val === undefined ? "" : val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeStorageGet(key) {
    try {
      const raw = window.localStorage.getItem(key);
      return raw ? JSON.parse(raw) : null;
    } catch (e) {
      return null;
    }
  }

  function safeStorageSet(key, value) {
    try {
      window.localStorage.setItem(key, JSON.stringify(value));
    } catch (e) {
      // Ignore storage errors in restricted offline contexts.
    }
  }

  const defaultState = {
    mode: "study", // study | quiz
    syntaxView: "full", // plain | backbone | full
    clozeView: "filled", // blanks | filled
    theme: "light",
    readSections: {},
    answers: {},
    showWrongOnly: false,
    expandAllAnalysis: false,
    essayShowHighlights: true,
    essayShowFrames: true,
    essayShowVocab: true
  };

  const saved = safeStorageGet(STORAGE_KEY) || {};
  const state = Object.assign({}, defaultState, saved, {
    readSections: Object.assign({}, saved.readSections || {}),
    answers: Object.assign({}, saved.answers || {})
  });
  let expandedSents = Object.create(null);
  let expandedTrans = Object.create(null);
  if (IS_DRAFT_MISSING) {
    state.clozeView = "blanks";
  }

  function persistState() {
    safeStorageSet(STORAGE_KEY, state);
  }

  let toastTimer = null;
  function showToast(msg) {
    const el = document.getElementById("toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      el.classList.remove("show");
    }, 1900);
  }

  function applyTheme() {
    document.documentElement.setAttribute("data-theme", state.theme === "dark" ? "dark" : "light");
    const btn = document.getElementById("theme-toggle");
    if (btn) btn.textContent = state.theme === "dark" ? "☀ 浅色" : "☾ 深色";
  }

  function renderTextWithSpans(text, matches, renderFn) {
    if (!matches.length) return escapeHtml(text);
    matches.sort(function (a, b) {
      if (a.start !== b.start) return a.start - b.start;
      const lenDiff = (b.end - b.start) - (a.end - a.start);
      if (lenDiff !== 0) return lenDiff;
      return (a.kind === "vocab" ? 0 : 1) - (b.kind === "vocab" ? 0 : 1);
    });
    const accepted = [];
    let cursor = 0;
    for (const m of matches) {
      if (m.start >= cursor && m.end > m.start) {
        accepted.push(m);
        cursor = m.end;
      }
    }
    let out = "";
    let pos = 0;
    for (const m of accepted) {
      if (m.start > pos) out += escapeHtml(text.slice(pos, m.start));
      out += renderFn(text.slice(m.start, m.end), m);
      pos = m.end;
    }
    if (pos < text.length) out += escapeHtml(text.slice(pos));
    return out;
  }

  function findTermMatches(text, terms) {
    const matches = [];
    const lowerText = text.toLowerCase();
    for (const t of terms) {
      const needle = String(t.surface || "").trim();
      if (!needle) continue;
      const lowerNeedle = needle.toLowerCase();
      let from = 0;
      const asciiStart = /[a-z0-9]/i.test(needle[0]);
      const asciiEnd = /[a-z0-9]/i.test(needle[needle.length - 1]);
      while (from <= lowerText.length - lowerNeedle.length) {
        const idx = lowerText.indexOf(lowerNeedle, from);
        if (idx === -1) break;
        const end = idx + lowerNeedle.length;
        const prevCh = idx > 0 ? lowerText[idx - 1] : "";
        const nextCh = end < lowerText.length ? lowerText[end] : "";
        const leftOk = !asciiStart || !/[a-z0-9]/i.test(prevCh);
        const rightOk = !asciiEnd || !/[a-z0-9]/i.test(nextCh);
        if (leftOk && rightOk) {
          matches.push(Object.assign({ start: idx, end: end }, t));
        }
        from = idx + Math.max(1, lowerNeedle.length);
      }
    }
    return matches;
  }

  function renderTextWithVocab(text, vocabRefs) {
    if (!vocabRefs || !vocabRefs.length) return escapeHtml(text);
    const terms = vocabRefs.map(function (r) {
      return { surface: r.surface, vocabId: r.vocab_id };
    });
    const matches = findTermMatches(text, terms);
    return renderTextWithSpans(text, matches, function (slice, m) {
      const entry = vocabMap[m.vocabId];
      const cat = entry ? entry.category : "exam_core";
      return (
        '<button type="button" class="vocab-hit cat-' + escapeHtml(cat) +
        '" data-vocab-id="' + escapeHtml(m.vocabId) + '">' +
        escapeHtml(slice) +
        "</button>"
      );
    });
  }

  function renderClozeWithBlanks(text, vocabRefs) {
    const parts = String(text || "").split(/(\{\{\d+\}\})/g);
    return parts.map(function (part) {
      const m = part.match(/^\{\{(\d+)\}\}$/);
      if (m) {
        const qno = Number(m[1]);
        const chosen = state.answers[qno];
        const q = questionMap[qno];
        let label = "[" + qno + "]";
        let cls = "cloze-blank";
        if (chosen && q) {
          const opt = (q.options || []).find(function (o) { return o.key === chosen; });
          label = "[" + qno + ": " + chosen + (opt ? " " + opt.text : "") + "]";
          if (!IS_DRAFT_MISSING) {
            cls += chosen === q.correct_answer ? " answered-ok" : " answered-bad";
          }
        }
        return (
          '<button type="button" class="' + cls + '" data-jump-qno="' + qno + '">' +
          escapeHtml(label) + "</button>"
        );
      }
      return renderTextWithVocab(part, vocabRefs);
    }).join("");
  }

  function renderSentenceEnglish(sent, sectionType) {
    const isCloze = sectionType === "cloze";
    const useBlanks = isCloze && (state.clozeView === "blanks" || !sent.en_filled);
    if (useBlanks && sent.en_with_blanks) {
      return renderClozeWithBlanks(sent.en_with_blanks, sent.vocab_refs);
    }

    const baseText = isCloze ? (sent.en_filled || sent.en) : sent.en;
    const segs = sent.syntax_segments || [];
    if (state.syntaxView === "plain" || !segs.length) {
      return renderTextWithVocab(baseText, sent.vocab_refs);
    }

    const modeCls = state.syntaxView === "backbone" ? "syn-mode-backbone" : "syn-mode-full";
    const segHtml = segs.map(function (seg) {
      const role = seg.role || "plain";
      const inner = renderTextWithVocab(seg.text, sent.vocab_refs);
      if (role === "plain") return inner;
      const roleZh = SYNTAX_LABELS[role] || role;
      const title = roleZh + (seg.note ? " · " + seg.note : "");
      const secCls = BACKBONE_ROLES.has(role) ? " syn-core" : " syn-secondary";
      return (
        '<span class="syn-seg syn-' + escapeHtml(role) + secCls +
        '" title="' + escapeHtml(title) + '">' + inner + "</span>"
      );
    }).join("");
    return '<span class="' + modeCls + '">' + segHtml + "</span>";
  }

  function renderStars(n) {
    const count = Math.max(1, Math.min(5, Number(n) || 1));
    return "★".repeat(count) + "☆".repeat(5 - count);
  }

  function renderGrammarTagPills(tags) {
    if (!tags || !tags.length) return "";
    return tags.map(function (tid) {
      const card = grammarMap[tid];
      const title = card ? card.title : tid;
      return (
        '<button type="button" class="chip chip-primary chip-btn" data-open-grammar="' +
        escapeHtml(tid) + '">语法 · ' + escapeHtml(title) + "</button>"
      );
    }).join("");
  }

  function renderSyntaxLegend() {
    const el = document.getElementById("syntax-legend");
    if (!el) return;
    if (state.syntaxView === "plain") {
      el.classList.add("hidden");
      return;
    }
    el.classList.remove("hidden");
    const roles = state.syntaxView === "backbone"
      ? ["subject", "predicate", "object", "predicative", "inversion"]
      : ["subject", "predicate", "object", "predicative", "inversion", "attribute", "adverbial", "clause", "non_finite", "insertion", "connector"];
    el.innerHTML =
      '<strong>成分图例：</strong>' +
      roles.map(function (r) {
        return (
          '<span class="legend-item">' +
          '<span class="legend-swatch" style="background:var(--syn-' +
          (r === "non_finite" ? "nonfinite" : r) + ')"></span>' +
          escapeHtml(SYNTAX_LABELS[r] || r) +
          "</span>"
        );
      }).join("") +
      '<span class="chip" style="margin-left:auto">悬停着色片段查看说明 · 点击虚线词汇看释义</span>';
  }

  function renderSidebar() {
    const tocEl = document.getElementById("toc-list");
    const sections = EXAM.sections || [];
    let readCount = 0;
    const html = sections.map(function (sec) {
      const checked = Boolean(state.readSections[sec.id]);
      if (checked) readCount += 1;
      const typeLabel = SECTION_TYPE_LABELS[sec.type] || sec.type;
      const pts = sec.points !== null && sec.points !== undefined ? " · " + sec.points + "分" : "";
      return (
        '<li class="toc-item">' +
        '<input type="checkbox" data-read-sec="' + escapeHtml(sec.id) + '"' + (checked ? " checked" : "") + ' aria-label="标记已读 ' + escapeHtml(sec.section_label) + '">' +
        '<a class="toc-link" href="#sec-' + escapeHtml(sec.id) + '">' +
        "<span>" + escapeHtml(sec.section_label) + "</span>" +
        '<span class="toc-meta">' + escapeHtml(typeLabel + pts) + "</span>" +
        "</a></li>"
      );
    }).join("") +
      '<li class="toc-item">' +
      '<span style="width:15px;display:inline-block;text-align:center;color:var(--primary)">●</span>' +
      '<a class="toc-link" href="#vocab-panel">' +
      "<span>本卷重难点词汇</span>" +
      '<span class="toc-meta">共 ' + (EXAM.vocab || []).length + " 条</span>" +
      "</a></li>";
    if (tocEl) tocEl.innerHTML = html;

    const totalSec = sections.length || 1;
    const pct = Math.round((readCount / totalSec) * 100);
    const fill = document.getElementById("read-progress-fill");
    const readText = document.getElementById("read-progress-text");
    if (fill) fill.style.width = pct + "%";
    if (readText) readText.textContent = readCount + " / " + sections.length + " 板块已读";

    const qList = Object.values(questionMap);
    let answered = 0;
    let correct = 0;
    let wrong = 0;
    for (const q of qList) {
      const a = state.answers[q.question_no];
      if (a) {
        answered += 1;
        if (!IS_DRAFT_MISSING) {
          if (a === q.correct_answer) correct += 1;
          else wrong += 1;
        }
      }
    }
    const quizText = document.getElementById("quiz-stats-text");
    if (quizText) {
      quizText.textContent = IS_DRAFT_MISSING
        ? "已作答 " + answered + " / " + qList.length + "（待核对）"
        : "已答 " + answered + "/" + qList.length + " · 对 " + correct + " · 错 " + wrong;
    }

    const gWrap = document.getElementById("sidebar-grammar-list");
    if (gWrap) {
      gWrap.innerHTML = GRAMMAR_CARDS.length
        ? GRAMMAR_CARDS.map(function (c) {
            return (
              '<button type="button" class="chip chip-btn" data-open-grammar="' +
              escapeHtml(c.id) + '">' + escapeHtml(c.title) + "</button>"
            );
          }).join("")
        : '<span class="toc-meta">本卷无关联语法卡片</span>';
    }
  }

  function renderQuestionCard(q) {
    const qno = q.question_no;
    const chosen = state.answers[qno] || null;
    const isAnswered = chosen !== null;
    const isCorrect = isAnswered && !IS_DRAFT_MISSING && chosen === q.correct_answer;
    const isWrong = isAnswered && !IS_DRAFT_MISSING && chosen !== q.correct_answer;

    if (state.showWrongOnly && !isWrong) return "";

    const showAnalysis = state.expandAllAnalysis || isAnswered || (state.mode === "study" && IS_DRAFT_MISSING);

    const optsHtml = (q.options || []).map(function (opt) {
      let cls = "option-btn";
      if (isAnswered) {
        if (!IS_DRAFT_MISSING) {
          if (opt.key === q.correct_answer) cls += " correct";
          else if (opt.key === chosen) cls += " wrong";
        } else if (opt.key === chosen) {
          cls += " selected";
        }
      }
      return (
        '<button type="button" class="' + cls + '" data-qno="' + qno +
        '" data-opt="' + escapeHtml(opt.key) + '">' +
        '<span class="opt-key">' + escapeHtml(opt.key) + ".</span>" +
        "<span>" + escapeHtml(opt.text) + "</span>" +
        "</button>"
      );
    }).join("");

    let statusChip = "";
    if (IS_DRAFT_MISSING) {
      statusChip = '<span class="chip chip-warning">待核对答案（禁用自动判分）</span>';
    } else if (isCorrect) {
      statusChip = '<span class="chip chip-success">✓ 回答正确</span>';
    } else if (isWrong) {
      statusChip = '<span class="chip chip-danger">✗ 答错 · 正解 ' + escapeHtml(q.correct_answer) + "</span>";
    }

    const evIds = q.evidence_sentence_ids || [];
    const evBtn = evIds.length
      ? '<button type="button" class="btn btn-sm" data-highlight-evidence="' +
        escapeHtml(evIds.join(",")) + '">定位原文证据 (' + evIds.length + ")</button>"
      : "";

    const optAnalysis = (q.options || []).map(function (opt) {
      const right = !IS_DRAFT_MISSING && opt.is_correct;
      const errBadge = (!right && opt.error_type)
        ? '<span class="chip chip-danger">' + escapeHtml(ERROR_LABELS[opt.error_type] || opt.error_type) + "</span>"
        : (right ? '<span class="chip chip-success">正确选项</span>' : "");
      return (
        '<li class="opt-analysis-item ' + (right ? "is-right" : "is-distractor") + '">' +
        "<strong>" + escapeHtml(opt.key) + ". " + escapeHtml(opt.text) + "</strong> " +
        errBadge +
        (opt.zh ? ' <span style="color:var(--text-soft)">（' + escapeHtml(opt.zh) + "）</span>" : "") +
        (opt.analysis ? "<div>" + escapeHtml(opt.analysis) + "</div>" : "") +
        "</li>"
      );
    }).join("");

    const stepsHtml = (q.solution_steps || []).length
      ? '<div><strong>解题步骤：</strong><ol class="solution-steps">' +
        q.solution_steps.map(function (st) { return "<li>" + escapeHtml(st) + "</li>"; }).join("") +
        "</ol></div>"
      : "";

    const paraHtml = q.paraphrase_pair
      ? '<div class="paraphrase-box"><strong>同义改写：</strong>' + escapeHtml(q.paraphrase_pair) + "</div>"
      : "";

    return (
      '<article class="question-card" id="question-' + qno + '">' +
      '<div class="question-head">' +
      '<span class="qno-badge">Q' + qno + "</span>" +
      '<span class="chip">' + escapeHtml(q.question_type || "") + "</span>" +
      statusChip +
      '<span style="margin-left:auto">' + evBtn + "</span>" +
      "</div>" +
      (q.stem ? '<div class="question-stem">' + escapeHtml(q.stem) + "</div>" : "") +
      (q.stem_zh ? '<div class="question-stem-zh">' + escapeHtml(q.stem_zh) + "</div>" : "") +
      '<div class="options-list">' + optsHtml + "</div>" +
      '<div class="question-analysis' + (showAnalysis ? "" : " hidden") + '">' +
      paraHtml +
      stepsHtml +
      '<ul class="opt-analysis-list">' + optAnalysis + "</ul>" +
      "</div>" +
      "</article>"
    );
  }

  function renderTranslationItem(item) {
    const defaultShowDetail = state.mode === "study";
    const showDetail = item.question_no in expandedTrans
      ? expandedTrans[item.question_no]
      : defaultShowDetail;
    const rows = (item.score_chunks || []).map(function (ch) {
      return (
        "<tr>" +
        '<td style="font-family:var(--font-serif)">' + escapeHtml(ch.en_chunk) + "</td>" +
        "<td>" + escapeHtml(ch.literal) + "</td>" +
        "<td>" + escapeHtml(ch.polished) + "</td>" +
        "<td>" + escapeHtml(ch.trap_note) + "</td>" +
        "</tr>"
      );
    }).join("");

    const pitfalls = (item.pitfalls || []).length
      ? '<div><strong>易错陷阱：</strong><ul class="grammar-notes-list">' +
        item.pitfalls.map(function (p) { return "<li>" + escapeHtml(p) + "</li>"; }).join("") +
        "</ul></div>"
      : "";

    const officialBlock = item.official_zh
      ? escapeHtml(item.official_zh)
      : '<span class="chip chip-warning">待核对答案</span>';

    return (
      '<article class="translation-card" id="question-' + item.question_no + '">' +
      '<div class="question-head">' +
      '<span class="qno-badge">Q' + item.question_no + "</span>" +
      '<span class="chip chip-accent">英译汉</span>' +
      '<button type="button" class="btn btn-sm" data-highlight-evidence="' +
      escapeHtml(item.sentence_id) + '">定位原句</button>' +
      '<button type="button" class="btn btn-sm" data-toggle-trans="' + item.question_no +
      '" style="margin-left:auto">' + (showDetail ? "隐藏解析" : "显示答案与采分点") + "</button>" +
      "</div>" +
      '<div class="underlined-en">' + escapeHtml(item.underlined_en) + "</div>" +
      '<div class="trans-detail' + (showDetail ? "" : " hidden") + '" id="trans-detail-' + item.question_no + '">' +
      '<div class="data-table-wrap"><table class="data-table">' +
      "<thead><tr><th>英文意群</th><th>直译</th><th>润色译文</th><th>踩坑提示</th></tr></thead>" +
      "<tbody>" + rows + "</tbody></table></div>" +
      '<div class="trans-compare">' +
      '<div class="trans-box"><strong>参考译文：</strong><div>' + officialBlock + "</div></div>" +
      '<div class="trans-box"><strong>高分润色：</strong><div>' + escapeHtml(item.polished_zh) + "</div></div>" +
      "</div>" +
      pitfalls +
      "</div>" +
      "</article>"
    );
  }

  function renderEssayParagraphText(para, taskVocabRefs) {
    const text = para.en || "";
    const terms = [];
    if (state.essayShowHighlights) {
      for (const h of para.highlights || []) {
        if (h) terms.push({ surface: h, kind: "hl" });
      }
    }
    if (state.essayShowVocab) {
      for (const vid of taskVocabRefs || []) {
        const entry = vocabMap[vid];
        if (entry && entry.headword) {
          terms.push({ surface: entry.headword, kind: "vocab", vocabId: vid });
        }
      }
    }
    if (!terms.length) return escapeHtml(text);
    const matches = findTermMatches(text, terms);
    return renderTextWithSpans(text, matches, function (slice, m) {
      if (m.kind === "vocab") {
        const entry = vocabMap[m.vocabId];
        const cat = entry ? entry.category : "writing_phrase";
        return (
          '<button type="button" class="vocab-hit cat-' + escapeHtml(cat) +
          '" data-vocab-id="' + escapeHtml(m.vocabId) + '">' + escapeHtml(slice) + "</button>"
        );
      }
      return '<mark class="essay-hl">' + escapeHtml(slice) + "</mark>";
    });
  }

  function renderWritingTask(task) {
    const imgs = (task.images || []).map(function (img) {
      const uri = IMAGE_MAP[img.path] || "";
      return (
        '<figure class="writing-figure">' +
        (uri ? '<img src="' + escapeHtml(uri) + '" alt="' + escapeHtml(img.alt_text || img.caption || "") + '">' : '<div class="empty-state">图片缺失</div>') +
        "<figcaption>" + escapeHtml(img.caption || "") + "</figcaption>" +
        (img.alt_text ? '<div class="writing-alt"><strong>图意文字说明：</strong>' + escapeHtml(img.alt_text) + "</div>" : "") +
        "</figure>"
      );
    }).join("");

    const analysis = task.analysis || {};
    const outlineHtml = (analysis.outline || []).length
      ? '<ol class="solution-steps">' +
        analysis.outline.map(function (line) { return "<li>" + escapeHtml(line) + "</li>"; }).join("") +
        "</ol>"
      : "";

    const essay = task.model_essay || {};
    const parasHtml = (essay.paragraphs || []).map(function (p) {
      return (
        '<div class="essay-para">' +
        '<div class="sentence-meta"><span class="chip">' + escapeHtml(p.role) + "</span></div>" +
        '<div class="essay-para-en">' + renderEssayParagraphText(p, task.vocab_refs) + "</div>" +
        (p.zh ? '<div class="essay-para-zh">' + escapeHtml(p.zh) + "</div>" : "") +
        (state.essayShowFrames && p.frame_pattern
          ? '<div class="essay-frame-note">句型模板：' + escapeHtml(p.frame_pattern) + "</div>"
          : "") +
        "</div>"
      );
    }).join("");

    const framesHtml = state.essayShowFrames && (task.reusable_frames || []).length
      ? '<div class="writing-analysis-box"><strong>可复用写作句型：</strong><ul class="grammar-notes-list">' +
        task.reusable_frames.map(function (f) { return '<li style="font-family:var(--font-mono);font-size:0.82rem">' + escapeHtml(f) + "</li>"; }).join("") +
        "</ul></div>"
      : "";

    const vocabChips = (task.vocab_refs || []).map(function (vid) {
      const entry = vocabMap[vid];
      if (!entry) return "";
      return (
        '<button type="button" class="chip chip-accent chip-btn" data-vocab-id="' +
        escapeHtml(vid) + '">' + escapeHtml(entry.headword) + " · " + escapeHtml(entry.context_meaning) + "</button>"
      );
    }).join("");

    const wl = task.word_limit || {};
    return (
      '<article id="question-' + task.question_no + '">' +
      '<div class="question-head">' +
      '<span class="qno-badge">Q' + task.question_no + "</span>" +
      '<span class="chip chip-primary">' + escapeHtml(task.genre) + "</span>" +
      '<span class="chip">' + escapeHtml(wl.target_text || "") + " (" + Number(wl.min || 0) + "–" + Number(wl.max || 0) + "词)</span>" +
      '<span class="chip">' + Number(task.points || 0) + "分</span>" +
      "</div>" +
      '<div class="directions-box"><div>' + escapeHtml(task.directions_en || "") + "</div>" +
      (task.directions_zh ? '<div style="margin-top:0.35rem;font-family:var(--font-sans);font-size:0.86rem">' + escapeHtml(task.directions_zh) + "</div>" : "") +
      "</div>" +
      (imgs ? '<div class="writing-images">' + imgs + "</div>" : "") +
      '<div class="writing-analysis-box">' +
      '<div class="detail-row"><span class="detail-label">审题立意：</span>' + escapeHtml(analysis.topic_intent || "") + "</div>" +
      (analysis.visual_data_reading
        ? '<div class="detail-row"><span class="detail-label">图表数据解读：</span>' + escapeHtml(analysis.visual_data_reading) + "</div>"
        : "") +
      '<div class="detail-row"><span class="detail-label">段落提纲：</span>' + outlineHtml + "</div>" +
      "</div>" +
      '<div class="essay-card">' +
      '<div class="section-toolbar">' +
      '<div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap">' +
      '<span class="chip chip-accent">原创参考范文</span>' +
      '<span class="chip">' + Number(essay.word_count || 0) + " 词</span>" +
      "</div>" +
      '<div style="display:flex;gap:0.35rem;flex-wrap:wrap">' +
      '<button type="button" class="btn btn-sm' + (state.essayShowHighlights ? " active" : "") + '" data-toggle-essay="hl">亮眼表达</button>' +
      '<button type="button" class="btn btn-sm' + (state.essayShowFrames ? " active" : "") + '" data-toggle-essay="frames">句型模板</button>' +
      '<button type="button" class="btn btn-sm' + (state.essayShowVocab ? " active" : "") + '" data-toggle-essay="vocab">关联词汇</button>' +
      "</div>" +
      "</div>" +
      parasHtml +
      framesHtml +
      (vocabChips ? '<div style="display:flex;flex-wrap:wrap;gap:0.35rem;margin-top:0.55rem">' + vocabChips + "</div>" : "") +
      "</div>" +
      "</article>"
    );
  }

  function renderSections() {
    const container = document.getElementById("sections-container");
    if (!container) return;

    const html = (EXAM.sections || []).map(function (sec) {
      const typeLabel = SECTION_TYPE_LABELS[sec.type] || sec.type;
      const pts = sec.points !== null && sec.points !== undefined ? sec.points + "分" : "";
      const isCloze = sec.type === "cloze";

      let clozeBar = "";
      if (isCloze) {
        clozeBar = (
          '<div class="section-toolbar">' +
          '<div class="seg-group" role="group" aria-label="完形原文切换">' +
          '<button type="button" class="seg-btn' + (state.clozeView === "blanks" ? " active" : "") + '" data-cloze-view="blanks">带空原文</button>' +
          '<button type="button" class="seg-btn' + (state.clozeView === "filled" ? " active" : "") + '" data-cloze-view="filled"' + (IS_DRAFT_MISSING ? " disabled" : "") + '>答案还原句</button>' +
          "</div>" +
          (IS_DRAFT_MISSING ? '<span class="chip chip-warning">PDF 缺答案 · 暂显示带空原文</span>' : "") +
          "</div>"
        );
      }

      const paragraphsHtml = (sec.paragraphs || []).map(function (para) {
        const sentsHtml = (para.sentences || []).map(function (sent) {
          const defaultShowSent = state.mode === "study";
          const showZh = sent.id in expandedSents
            ? expandedSents[sent.id]
            : defaultShowSent;
          const showDetail = sent.is_complex && showZh;
          return (
            '<div class="sentence-card' + (sent.is_complex ? " is-complex" : "") + '" id="' + escapeHtml(sent.id) + '">' +
            '<div class="sentence-meta">' +
            '<span class="sentence-id">' + escapeHtml(sent.id) + "</span>" +
            '<span class="stars" title="难度 ' + Number(sent.difficulty || 1) + '/5">' + renderStars(sent.difficulty) + "</span>" +
            (sent.is_complex ? '<span class="chip chip-accent">长难句</span>' : "") +
            renderGrammarTagPills(sent.grammar_tags) +
            '<button type="button" class="btn btn-sm" style="margin-left:auto" data-toggle-sent="' + escapeHtml(sent.id) + '">' +
            (showZh ? "收起译析" : "展开译析") + "</button>" +
            "</div>" +
            '<div class="sentence-en">' + renderSentenceEnglish(sent, sec.type) + "</div>" +
            '<div class="sentence-zh' + (showZh ? "" : " hidden") + '" id="sent-zh-' + escapeHtml(sent.id) + '">' +
            escapeHtml(sent.zh || "") + "</div>" +
            (sent.is_complex
              ? '<div class="sentence-detail' + (showDetail ? "" : " hidden") + '" id="sent-detail-' + escapeHtml(sent.id) + '">' +
                (sent.literal_zh ? '<div class="detail-row"><span class="detail-label">直译：</span>' + escapeHtml(sent.literal_zh) + "</div>" : "") +
                (sent.syntax_outline ? '<div class="detail-row"><span class="detail-label">结构拆解：</span><div class="syntax-outline-box">' + escapeHtml(sent.syntax_outline) + "</div></div>" : "") +
                ((sent.grammar_notes || []).length
                  ? '<div class="detail-row"><span class="detail-label">语法精讲：</span><ul class="grammar-notes-list">' +
                    sent.grammar_notes.map(function (n) { return "<li>" + escapeHtml(n) + "</li>"; }).join("") +
                    "</ul></div>"
                  : "") +
                "</div>"
              : "") +
            "</div>"
          );
        }).join("");

        return (
          '<div class="paragraph-block">' +
          '<div class="paragraph-head">' +
          '<span class="chip chip-primary">P' + Number(para.paragraph_no || 0) + "</span>" +
          (para.role_note ? "<span>" + escapeHtml(para.role_note) + "</span>" : "") +
          "</div>" +
          sentsHtml +
          "</div>"
        );
      }).join("");

      let questionsHtml = "";
      if ((sec.questions || []).length) {
        const cards = sec.questions.map(renderQuestionCard).filter(Boolean);
        questionsHtml = (
          '<div class="questions-wrap">' +
          '<div class="section-toolbar">' +
          '<strong>题目自测（' + sec.questions.length + " 题）</strong>" +
          '<div style="display:flex;gap:0.35rem;flex-wrap:wrap">' +
          '<button type="button" class="btn btn-sm' + (state.showWrongOnly ? " active" : "") + '" data-action="toggle-wrong">仅看错题</button>' +
          '<button type="button" class="btn btn-sm" data-action="toggle-expand-all">' + (state.expandAllAnalysis ? "收起解析" : "展开全部解析") + "</button>" +
          '<button type="button" class="btn btn-sm" data-action="reset-answers">重置作答</button>' +
          "</div></div>" +
          (cards.length ? cards.join("") : '<div class="empty-state">当前没有错题记录。</div>') +
          "</div>"
        );
      }

      const transHtml = (sec.translation_items || []).length
        ? '<div class="questions-wrap">' + sec.translation_items.map(renderTranslationItem).join("") + "</div>"
        : "";

      const writingHtml = sec.writing_task ? renderWritingTask(sec.writing_task) : "";

      return (
        '<section class="section-card" id="sec-' + escapeHtml(sec.id) + '">' +
        '<div class="section-header">' +
        "<div><h2>" + escapeHtml(sec.section_label) + "</h2>" +
        (sec.title ? '<div class="section-subtitle">' + escapeHtml(sec.title) + "</div>" : "") +
        "</div>" +
        '<div style="display:flex;gap:0.35rem;align-items:center">' +
        '<span class="chip">' + escapeHtml(typeLabel) + "</span>" +
        (pts ? '<span class="chip chip-primary">' + escapeHtml(pts) + "</span>" : "") +
        "</div></div>" +
        (sec.directions ? '<div class="directions-box">' + escapeHtml(sec.directions) + "</div>" : "") +
        clozeBar +
        paragraphsHtml +
        questionsHtml +
        transHtml +
        writingHtml +
        "</section>"
      );
    }).join("");

    container.innerHTML = html;
  }

  let vocabFilter = "all";
  let vocabQuery = "";

  function renderVocabPanel() {
    const grid = document.getElementById("vocab-grid");
    if (!grid) return;
    const q = vocabQuery.trim().toLowerCase();
    const list = (EXAM.vocab || []).filter(function (v) {
      if (vocabFilter === "non_core" && v.in_core_vocab) return false;
      if (vocabFilter !== "all" && vocabFilter !== "non_core" && v.category !== vocabFilter) return false;
      if (!q) return true;
      return (
        (v.headword || "").toLowerCase().includes(q) ||
        (v.context_meaning || "").toLowerCase().includes(q) ||
        (v.base_meaning || "").toLowerCase().includes(q) ||
        (v.note || "").toLowerCase().includes(q)
      );
    });
    if (!list.length) {
      grid.innerHTML = '<div class="empty-state">没有匹配的词汇条目。</div>';
      return;
    }
    grid.innerHTML = list.map(function (v) {
      const catLabel = VOCAB_CAT_LABELS[v.category] || v.category;
      const catCls = v.category === "rare_meaning" ? "chip-accent" : "chip";
      const coreBadge = v.in_core_vocab
        ? '<span class="chip chip-success">基础词库' + (v.core_unit ? " · " + escapeHtml(v.core_unit) : "") + "</span>"
        : '<span class="chip chip-warning">未在基础词库</span>';
      const refs = (v.sentence_ids || []).map(function (sid) {
        return '<button type="button" class="chip chip-btn" data-jump-sent="' + escapeHtml(sid) + '">' + escapeHtml(sid) + "</button>";
      }).join("");
      return (
        '<div class="vocab-card">' +
        '<div class="vocab-card-head">' +
        '<span class="vocab-headword">' + escapeHtml(v.headword) + "</span>" +
        '<span class="chip ' + catCls + '">' + escapeHtml(catLabel) + "</span>" +
        "</div>" +
        '<div style="color:var(--text-faint);font-size:0.78rem;margin-bottom:0.25rem">' +
        escapeHtml(v.phonetic || "") + (v.pos ? " " + escapeHtml(v.pos) : "") + " " + coreBadge +
        "</div>" +
        "<div><strong>语境义：</strong>" + escapeHtml(v.context_meaning || "") + "</div>" +
        (v.base_meaning ? "<div><strong>常见义：</strong>" + escapeHtml(v.base_meaning) + "</div>" : "") +
        (v.note ? '<div style="color:var(--text-soft);margin-top:0.22rem">' + escapeHtml(v.note) + "</div>" : "") +
        (refs ? '<div style="display:flex;flex-wrap:wrap;gap:0.25rem;margin-top:0.38rem">' + refs + "</div>" : "") +
        "</div>"
      );
    }).join("");
  }

  function showVocabPopover(vocabId, anchorEl) {
    const entry = vocabMap[vocabId];
    const pop = document.getElementById("vocab-popover");
    if (!entry || !pop || !anchorEl) return;
    const catLabel = VOCAB_CAT_LABELS[entry.category] || entry.category;
    const catCls = entry.category === "rare_meaning" ? "chip-accent" : "chip-primary";
    const coreBadge = entry.in_core_vocab
      ? '<span class="chip chip-success">基础核心词' + (entry.core_unit ? " · " + escapeHtml(entry.core_unit) : "") + "</span>"
      : '<span class="chip chip-warning">未在基础词库</span>';

    pop.innerHTML =
      '<div style="display:flex;align-items:center;justify-content:space-between;gap:0.4rem;margin-bottom:0.3rem">' +
      '<div><strong style="font-family:var(--font-serif);font-size:1.05rem;color:var(--primary)">' + escapeHtml(entry.headword) + "</strong> " +
      '<span style="color:var(--text-faint);font-size:0.78rem">' + escapeHtml(entry.phonetic || "") + " " + escapeHtml(entry.pos || "") + "</span></div>" +
      '<button type="button" class="popover-close" data-close-popover aria-label="关闭">×</button>' +
      "</div>" +
      '<div style="display:flex;flex-wrap:wrap;gap:0.3rem;margin-bottom:0.4rem">' +
      '<span class="chip ' + catCls + '">' + escapeHtml(catLabel) + "</span>" + coreBadge +
      "</div>" +
      "<div><strong>语境义：</strong>" + escapeHtml(entry.context_meaning || "") + "</div>" +
      (entry.base_meaning ? "<div><strong>基础义：</strong>" + escapeHtml(entry.base_meaning) + "</div>" : "") +
      (entry.note ? '<div style="margin-top:0.3rem;color:var(--text-soft)">' + escapeHtml(entry.note) + "</div>" : "");

    pop.classList.remove("hidden");
    const rect = anchorEl.getBoundingClientRect();
    const popRect = pop.getBoundingClientRect();
    let top = rect.bottom + 8;
    let left = rect.left;
    if (left + popRect.width > window.innerWidth - 12) {
      left = Math.max(12, window.innerWidth - popRect.width - 12);
    }
    if (top + popRect.height > window.innerHeight - 12) {
      top = Math.max(12, rect.top - popRect.height - 8);
    }
    pop.style.top = top + "px";
    pop.style.left = left + "px";
  }

  let popoverPinned = false;
  function hideVocabPopover() {
    const pop = document.getElementById("vocab-popover");
    if (pop) pop.classList.add("hidden");
    popoverPinned = false;
  }

  function openGrammarDrawer(cardId) {
    const card = grammarMap[cardId];
    const drawer = document.getElementById("grammar-drawer");
    const backdrop = document.getElementById("drawer-backdrop");
    const titleEl = document.getElementById("drawer-title");
    const bodyEl = document.getElementById("drawer-body");
    if (!card || !drawer || !backdrop || !bodyEl || !titleEl) return;

    titleEl.innerHTML =
      '<div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap">' +
      '<span>' + escapeHtml(card.title) + "</span>" +
      '<span class="chip chip-primary">' + escapeHtml(card.category) + "</span></div>";

    const rulesHtml = (card.core_rules || []).map(function (r) { return "<li>" + escapeHtml(r) + "</li>"; }).join("");
    const pitHtml = (card.pitfalls || []).map(function (p) { return "<li>" + escapeHtml(p) + "</li>"; }).join("");
    let tableHtml = "";
    if (card.comparison_table && (card.comparison_table.headers || []).length) {
      const ths = card.comparison_table.headers.map(function (h) { return "<th>" + escapeHtml(h) + "</th>"; }).join("");
      const trs = (card.comparison_table.rows || []).map(function (row) {
        return "<tr>" + row.map(function (c) { return "<td>" + escapeHtml(c) + "</td>"; }).join("") + "</tr>";
      }).join("");
      tableHtml =
        '<h3>对比速查表</h3><div class="data-table-wrap"><table class="data-table"><thead><tr>' +
        ths + "</tr></thead><tbody>" + trs + "</tbody></table></div>";
    }
    const exHtml = (card.mini_exercises || []).map(function (ex, idx) {
      return (
        '<div class="mini-ex-card">' +
        "<div><strong>微练习 " + (idx + 1) + "：</strong>" + escapeHtml(ex.prompt) + "</div>" +
        '<button type="button" class="btn btn-sm" style="margin-top:0.4rem" data-toggle-ex="' + idx + '">显示答案与解析</button>' +
        '<div class="mini-ex-answer hidden" id="drawer-ex-' + idx + '">' +
        "<div><strong>答案：</strong>" + escapeHtml(ex.answer) + "</div>" +
        '<div style="margin-top:0.2rem"><strong>解析：</strong>' + escapeHtml(ex.explanation) + "</div>" +
        "</div></div>"
      );
    }).join("");

    bodyEl.innerHTML =
      '<div><strong>核心公式</strong><div class="formula-box">' + escapeHtml(card.formula) + "</div></div>" +
      '<h3>核心规则</h3><ul class="grammar-notes-list">' + rulesHtml + "</ul>" +
      '<h3>常见误区</h3><ul class="grammar-notes-list">' + pitHtml + "</ul>" +
      tableHtml +
      '<div class="mnemonic-box">记忆口诀：' + escapeHtml(card.mnemonic) + "</div>" +
      '<div class="paraphrase-box"><strong>实战提示：</strong>' + escapeHtml(card.summary_tip) + "</div>" +
      "<h3>互动微练习</h3>" + exHtml;

    drawer.classList.remove("hidden");
    backdrop.classList.remove("hidden");
  }

  function closeGrammarDrawer() {
    const drawer = document.getElementById("grammar-drawer");
    const backdrop = document.getElementById("drawer-backdrop");
    if (drawer) drawer.classList.add("hidden");
    if (backdrop) backdrop.classList.add("hidden");
  }

  function highlightSentences(ids) {
    document.querySelectorAll(".evidence-hit").forEach(function (el) {
      el.classList.remove("evidence-hit");
    });
    let first = null;
    for (const sid of ids) {
      const el = document.getElementById(sid);
      if (el) {
        el.classList.add("evidence-hit");
        el.classList.remove("pulse-highlight");
        void el.offsetWidth;
        el.classList.add("pulse-highlight");
        if (!first) first = el;
      }
    }
    if (first) {
      first.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  function syncToolbarButtons() {
    document.querySelectorAll("[data-mode]").forEach(function (btn) {
      btn.classList.toggle("active", btn.getAttribute("data-mode") === state.mode);
    });
    document.querySelectorAll("[data-syntax-view]").forEach(function (btn) {
      btn.classList.toggle("active", btn.getAttribute("data-syntax-view") === state.syntaxView);
    });
  }

  function renderAll() {
    applyTheme();
    syncToolbarButtons();
    renderSyntaxLegend();
    renderSidebar();
    renderSections();
    renderVocabPanel();
  }

  // Event delegation
  document.addEventListener("click", function (ev) {
    const target = ev.target;
    if (!(target instanceof Element)) return;

    if (target.closest("[data-close-popover]")) {
      hideVocabPopover();
      return;
    }

    const vocabHit = target.closest("[data-vocab-id]");
    if (vocabHit) {
      ev.stopPropagation();
      popoverPinned = true;
      showVocabPopover(vocabHit.getAttribute("data-vocab-id"), vocabHit);
      return;
    }

    if (!target.closest("#vocab-popover")) {
      hideVocabPopover();
    }

    const modeBtn = target.closest("[data-mode]");
    if (modeBtn) {
      const nextMode = modeBtn.getAttribute("data-mode");
      if (nextMode !== state.mode) {
        expandedSents = Object.create(null);
        expandedTrans = Object.create(null);
      }
      state.mode = nextMode;
      if (nextMode === "quiz") {
        state.clozeView = "blanks";
      } else if (!IS_DRAFT_MISSING) {
        state.clozeView = "filled";
      }
      persistState();
      renderAll();
      return;
    }

    const synBtn = target.closest("[data-syntax-view]");
    if (synBtn) {
      state.syntaxView = synBtn.getAttribute("data-syntax-view");
      persistState();
      syncToolbarButtons();
      renderSyntaxLegend();
      renderSections();
      return;
    }

    const clozeBtn = target.closest("[data-cloze-view]");
    if (clozeBtn && !clozeBtn.hasAttribute("disabled")) {
      state.clozeView = clozeBtn.getAttribute("data-cloze-view");
      persistState();
      renderSections();
      return;
    }

    if (target.closest("#theme-toggle")) {
      state.theme = state.theme === "dark" ? "light" : "dark";
      persistState();
      applyTheme();
      return;
    }

    if (target.closest("#sidebar-toggle")) {
      const sb = document.getElementById("sidebar");
      if (sb) sb.classList.toggle("open");
      return;
    }

    const gBtn = target.closest("[data-open-grammar]");
    if (gBtn) {
      openGrammarDrawer(gBtn.getAttribute("data-open-grammar"));
      return;
    }

    if (target.closest("#drawer-close") || target.closest("#drawer-backdrop")) {
      closeGrammarDrawer();
      return;
    }

    const exBtn = target.closest("[data-toggle-ex]");
    if (exBtn) {
      const idx = exBtn.getAttribute("data-toggle-ex");
      const box = document.getElementById("drawer-ex-" + idx);
      if (box) {
        const willShow = box.classList.contains("hidden");
        box.classList.toggle("hidden", !willShow);
        exBtn.textContent = willShow ? "隐藏答案" : "显示答案与解析";
      }
      return;
    }

    const optBtn = target.closest("[data-opt][data-qno]");
    if (optBtn) {
      const qno = Number(optBtn.getAttribute("data-qno"));
      const key = optBtn.getAttribute("data-opt");
      state.answers[qno] = key;
      persistState();
      renderSidebar();
      renderSections();
      const q = questionMap[qno];
      if (q && (q.evidence_sentence_ids || []).length) {
        highlightSentences(q.evidence_sentence_ids);
      }
      return;
    }

    const evBtn = target.closest("[data-highlight-evidence]");
    if (evBtn) {
      const raw = evBtn.getAttribute("data-highlight-evidence") || "";
      highlightSentences(raw.split(",").filter(Boolean));
      return;
    }

    const jumpQ = target.closest("[data-jump-qno]");
    if (jumpQ) {
      const qno = jumpQ.getAttribute("data-jump-qno");
      const card = document.getElementById("question-" + qno);
      if (card) {
        card.scrollIntoView({ behavior: "smooth", block: "center" });
        card.classList.remove("pulse-highlight");
        void card.offsetWidth;
        card.classList.add("pulse-highlight");
      }
      return;
    }

    const jumpSent = target.closest("[data-jump-sent]");
    if (jumpSent) {
      const sid = jumpSent.getAttribute("data-jump-sent");
      highlightSentences([sid]);
      return;
    }

    const toggleSent = target.closest("[data-toggle-sent]");
    if (toggleSent) {
      const sid = toggleSent.getAttribute("data-toggle-sent");
      const zh = document.getElementById("sent-zh-" + sid);
      const det = document.getElementById("sent-detail-" + sid);
      const show = zh ? zh.classList.contains("hidden") : false;
      expandedSents[sid] = show;
      if (zh) zh.classList.toggle("hidden", !show);
      if (det) det.classList.toggle("hidden", !show);
      toggleSent.textContent = show ? "收起译析" : "展开译析";
      return;
    }

    const toggleTrans = target.closest("[data-toggle-trans]");
    if (toggleTrans) {
      const qno = toggleTrans.getAttribute("data-toggle-trans");
      const det = document.getElementById("trans-detail-" + qno);
      if (det) {
        const show = det.classList.contains("hidden");
        expandedTrans[qno] = show;
        det.classList.toggle("hidden", !show);
        toggleTrans.textContent = show ? "隐藏解析" : "显示答案与采分点";
      }
      return;
    }

    const actionBtn = target.closest("[data-action]");
    if (actionBtn) {
      const act = actionBtn.getAttribute("data-action");
      if (act === "toggle-wrong") {
        state.showWrongOnly = !state.showWrongOnly;
        persistState();
        renderSections();
      } else if (act === "toggle-expand-all") {
        state.expandAllAnalysis = !state.expandAllAnalysis;
        persistState();
        renderSections();
      } else if (act === "reset-answers") {
        state.answers = {};
        state.showWrongOnly = false;
        persistState();
        renderSidebar();
        renderSections();
        showToast("已重置本卷作答记录");
      }
      return;
    }

    const essayBtn = target.closest("[data-toggle-essay]");
    if (essayBtn) {
      const kind = essayBtn.getAttribute("data-toggle-essay");
      if (kind === "hl") state.essayShowHighlights = !state.essayShowHighlights;
      else if (kind === "frames") state.essayShowFrames = !state.essayShowFrames;
      else if (kind === "vocab") state.essayShowVocab = !state.essayShowVocab;
      persistState();
      renderSections();
      return;
    }

    const vChip = target.closest("[data-vocab-filter]");
    if (vChip) {
      vocabFilter = vChip.getAttribute("data-vocab-filter");
      document.querySelectorAll("[data-vocab-filter]").forEach(function (c) {
        c.classList.toggle("active", c.getAttribute("data-vocab-filter") === vocabFilter);
      });
      renderVocabPanel();
      return;
    }
  });

  document.addEventListener("change", function (ev) {
    const target = ev.target;
    if (!(target instanceof HTMLInputElement)) return;
    const secId = target.getAttribute("data-read-sec");
    if (secId) {
      state.readSections[secId] = target.checked;
      persistState();
      renderSidebar();
    }
  });

  document.addEventListener("mouseover", function (ev) {
    const target = ev.target;
    if (!(target instanceof Element)) return;
    if (popoverPinned) return;
    const vocabHit = target.closest("button.vocab-hit[data-vocab-id]");
    if (vocabHit) {
      showVocabPopover(vocabHit.getAttribute("data-vocab-id"), vocabHit);
    }
  });

  document.addEventListener("mouseout", function (ev) {
    const target = ev.target;
    if (!(target instanceof Element)) return;
    if (popoverPinned) return;
    const vocabHit = target.closest("button.vocab-hit[data-vocab-id]");
    if (vocabHit) {
      const rel = ev.relatedTarget;
      if (rel instanceof Element && (rel.closest("#vocab-popover") || rel.closest("button.vocab-hit[data-vocab-id]") === vocabHit)) {
        return;
      }
      hideVocabPopover();
    }
  });

  const vocabSearch = document.getElementById("vocab-search");
  if (vocabSearch) {
    vocabSearch.addEventListener("input", function () {
      vocabQuery = vocabSearch.value || "";
      renderVocabPanel();
    });
  }

  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") {
      hideVocabPopover();
      closeGrammarDrawer();
    }
  });

  renderAll();

  // Support deep linking like ./2024_英语一交互精读.html#2024-R1-P2-S1
  if (window.location.hash && window.location.hash.length > 1) {
    const rawId = decodeURIComponent(window.location.hash.slice(1));
    const el = document.getElementById(rawId);
    if (el) {
      setTimeout(function () {
        el.scrollIntoView({ behavior: "smooth", block: "center" });
        el.classList.add("pulse-highlight");
      }, 120);
    }
  }
})();
"""

_INDEX_JS = r"""
(function () {
  "use strict";

  const DATA_EL = document.getElementById("index-data");
  if (!DATA_EL) return;
  const PAYLOAD = JSON.parse(DATA_EL.textContent);
  const GRAMMAR_CARDS = PAYLOAD.grammarCards || [];
  const GRAMMAR_EXAMPLES = PAYLOAD.grammarExamples || {};
  const VOCAB_ENTRIES = (PAYLOAD.vocabIndex && PAYLOAD.vocabIndex.entries) ? PAYLOAD.vocabIndex.entries : [];

  const THEME_KEY = "kaoyan_en1_theme";

  const VOCAB_CAT_LABELS = {
    rare_meaning: "熟词僻义",
    collocation: "固定搭配",
    confusable: "易混辨析",
    exam_core: "核心词",
    writing_phrase: "写作亮点"
  };

  function escapeHtml(val) {
    return String(val === null || val === undefined ? "" : val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeStorageGet(k) {
    try { return window.localStorage.getItem(k); } catch (e) { return null; }
  }
  function safeStorageSet(k, v) {
    try { window.localStorage.setItem(k, v); } catch (e) {}
  }

  let theme = safeStorageGet(THEME_KEY) === "dark" ? "dark" : "light";
  function applyTheme() {
    document.documentElement.setAttribute("data-theme", theme);
    const btn = document.getElementById("theme-toggle");
    if (btn) btn.textContent = theme === "dark" ? "☀ 浅色" : "☾ 深色";
  }

  let grammarCat = "all";
  let grammarQuery = "";
  let selectedGrammarId = GRAMMAR_CARDS.length ? GRAMMAR_CARDS[0].id : null;

  function renderGrammarDetail(cardId) {
    const panel = document.getElementById("grammar-detail-panel");
    if (!panel) return;
    const card = GRAMMAR_CARDS.find(function (c) { return c.id === cardId; });
    if (!card) {
      panel.innerHTML = '<div class="empty-state">请选择左侧语法专题卡片查看详情与跨年真题例句。</div>';
      return;
    }
    const rulesHtml = (card.core_rules || []).map(function (r) { return "<li>" + escapeHtml(r) + "</li>"; }).join("");
    const pitHtml = (card.pitfalls || []).map(function (p) { return "<li>" + escapeHtml(p) + "</li>"; }).join("");
    let tableHtml = "";
    if (card.comparison_table && (card.comparison_table.headers || []).length) {
      const ths = card.comparison_table.headers.map(function (h) { return "<th>" + escapeHtml(h) + "</th>"; }).join("");
      const trs = (card.comparison_table.rows || []).map(function (row) {
        return "<tr>" + row.map(function (c) { return "<td>" + escapeHtml(c) + "</td>"; }).join("") + "</tr>";
      }).join("");
      tableHtml =
        '<h4>对比速查表</h4><div class="data-table-wrap"><table class="data-table"><thead><tr>' +
        ths + "</tr></thead><tbody>" + trs + "</tbody></table></div>";
    }
    const exHtml = (card.mini_exercises || []).map(function (ex, idx) {
      return (
        '<div class="mini-ex-card">' +
        "<div><strong>微练习 " + (idx + 1) + "：</strong>" + escapeHtml(ex.prompt) + "</div>" +
        '<button type="button" class="btn btn-sm" style="margin-top:0.35rem" data-toggle-idx-ex="' + idx + '">显示答案与解析</button>' +
        '<div class="mini-ex-answer hidden" id="idx-ex-' + idx + '">' +
        "<div><strong>答案：</strong>" + escapeHtml(ex.answer) + "</div>" +
        "<div><strong>解析：</strong>" + escapeHtml(ex.explanation) + "</div>" +
        "</div></div>"
      );
    }).join("");

    const examples = GRAMMAR_EXAMPLES[card.id] || [];
    const sentHtml = examples.length
      ? examples.map(function (s) {
          const href = "./" + Number(s.year) + "_英语一交互精读.html#" + encodeURIComponent(s.sentence_id);
          return (
            '<div class="example-sent-card">' +
            '<div style="display:flex;align-items:center;gap:0.4rem;flex-wrap:wrap;font-size:0.76rem">' +
            '<span class="chip chip-primary">' + Number(s.year) + " 年</span>" +
            '<span class="chip">' + escapeHtml(s.section_label) + "</span>" +
            '<a style="margin-left:auto" href="' + escapeHtml(href) + '">查看原句 →</a>' +
            "</div>" +
            '<div class="example-sent-en">' + escapeHtml(s.en) + "</div>" +
            '<div style="font-size:0.83rem;color:var(--text-soft)">' + escapeHtml(s.zh) + "</div>" +
            "</div>"
          );
        }).join("")
      : '<div class="empty-state">已完成年份中暂未出现引用该专题的例句。</div>';

    panel.innerHTML =
      '<div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap">' +
      '<h3 style="margin:0;font-size:1.15rem">' + escapeHtml(card.title) + "</h3>" +
      '<span class="chip chip-primary">' + escapeHtml(card.category) + "</span>" +
      '<span class="chip">真题例句 ' + examples.length + " 条</span></div>" +
      '<div class="formula-box">' + escapeHtml(card.formula) + "</div>" +
      "<h4>核心规则</h4><ul>" + rulesHtml + "</ul>" +
      "<h4>常见误区</h4><ul>" + pitHtml + "</ul>" +
      tableHtml +
      '<div class="mnemonic-box">记忆口诀：' + escapeHtml(card.mnemonic) + "</div>" +
      '<div style="margin:0.5rem 0;color:var(--text-soft)"><strong>总结提示：</strong>' + escapeHtml(card.summary_tip) + "</div>" +
      "<h4>互动微练习</h4>" + exHtml +
      "<h4>历年真题例句汇总</h4>" + sentHtml;
  }

  function renderGrammarList() {
    const listEl = document.getElementById("grammar-list");
    if (!listEl) return;
    const q = grammarQuery.trim().toLowerCase();
    const filtered = GRAMMAR_CARDS.filter(function (c) {
      if (grammarCat !== "all" && c.category !== grammarCat) return false;
      if (!q) return true;
      return (
        (c.title || "").toLowerCase().includes(q) ||
        (c.formula || "").toLowerCase().includes(q) ||
        (c.mnemonic || "").toLowerCase().includes(q) ||
        (c.core_rules || []).some(function (r) { return r.toLowerCase().includes(q); })
      );
    });
    if (!filtered.length) {
      listEl.innerHTML = '<div class="empty-state">没有匹配的语法专题。</div>';
      return;
    }
    if (!filtered.some(function (c) { return c.id === selectedGrammarId; })) {
      selectedGrammarId = filtered[0].id;
    }
    listEl.innerHTML = filtered.map(function (c) {
      const exCount = (GRAMMAR_EXAMPLES[c.id] || []).length;
      const activeCls = c.id === selectedGrammarId ? " active" : "";
      return (
        '<button type="button" class="grammar-list-item' + activeCls + '" data-select-grammar="' + escapeHtml(c.id) + '">' +
        '<span style="font-weight:700">' + escapeHtml(c.title) + "</span>" +
        '<span style="display:flex;gap:0.35rem;flex-wrap:wrap;font-size:0.75rem;color:var(--text-faint)">' +
        '<span>' + escapeHtml(c.category) + "</span><span>·</span><span>" + exCount + " 条真题例句</span>" +
        "</span></button>"
      );
    }).join("");
    renderGrammarDetail(selectedGrammarId);
  }

  let vocabFilter = "all";
  let vocabQuery = "";

  function renderVocabResults() {
    const wrap = document.getElementById("vocab-results");
    const countEl = document.getElementById("vocab-result-count");
    if (!wrap) return;
    const q = vocabQuery.trim().toLowerCase();
    const filtered = VOCAB_ENTRIES.filter(function (entry) {
      if (vocabFilter === "non_core" && entry.in_core_vocab) return false;
      if (vocabFilter !== "all" && vocabFilter !== "non_core" && entry.category !== vocabFilter) return false;
      if (!q) return true;
      if ((entry.headword || "").toLowerCase().includes(q)) return true;
      if ((entry.key || "").toLowerCase().includes(q)) return true;
      return (entry.items || []).some(function (it) {
        return (
          (it.context_meaning || "").toLowerCase().includes(q) ||
          (it.base_meaning || "").toLowerCase().includes(q) ||
          (it.note || "").toLowerCase().includes(q)
        );
      });
    });

    filtered.sort(function (a, b) {
      const yd = (b.years || []).length - (a.years || []).length;
      if (yd !== 0) return yd;
      const od = (b.occurrence_count || 0) - (a.occurrence_count || 0);
      if (od !== 0) return od;
      return String(a.key || "").localeCompare(String(b.key || ""));
    });

    if (countEl) countEl.textContent = "共匹配 " + filtered.length + " / " + VOCAB_ENTRIES.length + " 条";
    if (!filtered.length) {
      wrap.innerHTML = '<div class="empty-state">没有匹配的词汇。</div>';
      return;
    }

    const displayLimit = 200;
    const shown = filtered.slice(0, displayLimit);
    wrap.innerHTML = shown.map(function (entry) {
      const catLabel = VOCAB_CAT_LABELS[entry.category] || entry.category;
      const catCls = entry.category === "rare_meaning" ? "chip-accent" : "chip";
      const coreBadge = entry.in_core_vocab
        ? '<span class="chip chip-success">基础词库' + (entry.core_unit ? " · " + escapeHtml(entry.core_unit) : "") + "</span>"
        : '<span class="chip chip-warning">未在基础词库</span>';

      const items = entry.items || [];
      const firstItem = items[0] || {};
      const yearChips = items.map(function (it) {
        const sid = (it.sentence_ids || [])[0];
        if (sid) {
          const href = "./" + Number(it.year) + "_英语一交互精读.html#" + encodeURIComponent(sid);
          return '<a class="chip chip-btn" href="' + escapeHtml(href) + '">' + Number(it.year) + "年</a>";
        }
        return '<span class="chip">' + Number(it.year) + "年</span>";
      }).join("");

      const sampleBlock = firstItem.sample_en
        ? '<div class="vocab-sample"><div class="vocab-sample-en">' + escapeHtml(firstItem.sample_en) +
          '</div><div>' + escapeHtml(firstItem.sample_zh || "") + "</div></div>"
        : "";

      return (
        '<div class="vocab-index-card">' +
        '<div class="vocab-index-head">' +
        '<span class="vocab-headword">' + escapeHtml(entry.headword) + "</span>" +
        '<span class="chip ' + catCls + '">' + escapeHtml(catLabel) + "</span>" +
        "</div>" +
        '<div style="display:flex;flex-wrap:wrap;gap:0.28rem;margin-bottom:0.35rem">' +
        '<span class="chip chip-primary">跨 ' + (entry.years || []).length + " 年 · 共 " + (entry.occurrence_count || items.length) + " 次</span>" +
        coreBadge +
        "</div>" +
        "<div><strong>语境义：</strong>" + escapeHtml(firstItem.context_meaning || "") + "</div>" +
        (firstItem.base_meaning ? "<div><strong>基础义：</strong>" + escapeHtml(firstItem.base_meaning) + "</div>" : "") +
        '<div style="display:flex;flex-wrap:wrap;gap:0.25rem;margin-top:0.35rem">' + yearChips + "</div>" +
        sampleBlock +
        "</div>"
      );
    }).join("") +
    (filtered.length > displayLimit
      ? '<div class="empty-state" style="grid-column:1/-1">仅显示前 ' + displayLimit + " 条结果，请输入关键词缩小范围。</div>"
      : "");
  }

  document.addEventListener("click", function (ev) {
    const target = ev.target;
    if (!(target instanceof Element)) return;

    if (target.closest("#theme-toggle")) {
      theme = theme === "dark" ? "light" : "dark";
      safeStorageSet(THEME_KEY, theme);
      applyTheme();
      return;
    }

    const gCat = target.closest("[data-grammar-cat]");
    if (gCat) {
      grammarCat = gCat.getAttribute("data-grammar-cat");
      document.querySelectorAll("[data-grammar-cat]").forEach(function (b) {
        b.classList.toggle("active", b.getAttribute("data-grammar-cat") === grammarCat);
      });
      renderGrammarList();
      return;
    }

    const gItem = target.closest("[data-select-grammar]");
    if (gItem) {
      selectedGrammarId = gItem.getAttribute("data-select-grammar");
      renderGrammarList();
      return;
    }

    const exBtn = target.closest("[data-toggle-idx-ex]");
    if (exBtn) {
      const idx = exBtn.getAttribute("data-toggle-idx-ex");
      const box = document.getElementById("idx-ex-" + idx);
      if (box) {
        const show = box.classList.contains("hidden");
        box.classList.toggle("hidden", !show);
        exBtn.textContent = show ? "隐藏答案" : "显示答案与解析";
      }
      return;
    }

    const vFilter = target.closest("[data-vocab-filter]");
    if (vFilter) {
      vocabFilter = vFilter.getAttribute("data-vocab-filter");
      document.querySelectorAll("[data-vocab-filter]").forEach(function (b) {
        b.classList.toggle("active", b.getAttribute("data-vocab-filter") === vocabFilter);
      });
      renderVocabResults();
      return;
    }
  });

  const gSearch = document.getElementById("grammar-search");
  if (gSearch) {
    gSearch.addEventListener("input", function () {
      grammarQuery = gSearch.value || "";
      renderGrammarList();
    });
  }

  const vSearch = document.getElementById("vocab-search");
  if (vSearch) {
    vSearch.addEventListener("input", function () {
      vocabQuery = vSearch.value || "";
      renderVocabResults();
    });
  }

  applyTheme();
  renderGrammarList();
  renderVocabResults();
})();
"""


def _esc(val: Any) -> str:
    return html.escape(str("" if val is None else val), quote=True)


def render_exam_html(
    *,
    year: int,
    title: str,
    format_era: str,
    status: str,
    answer_source: str,
    answer_reference_note: str | None,
    is_draft_missing_answers: bool,
    payload_json: str,
) -> str:
    """Render a standalone, fully offline interactive HTML document for one exam year."""
    era_label = "早期题型 (2001–2004)" if format_era == "legacy_2001_2004" else "现代题型 (2005–2024)"
    draft_banner = ""
    if is_draft_missing_answers:
        note_suffix = f" {answer_reference_note}" if answer_reference_note else ""
        draft_banner = (
            '<div class="draft-banner" role="alert">'
            f"⚠ 待核对答案：本套真题原始资料缺少参考答案，自动判分已禁用，请结合精读内容自主核对。{_esc(note_suffix)}"
            "</div>"
        )
    status_chip_cls = "chip-warning" if is_draft_missing_answers else "chip-success"
    status_label = "待核对答案" if is_draft_missing_answers else _esc(status)

    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_esc(title)}</title>
  <style>{_COMMON_CSS}{_EXAM_CSS}</style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-left">
      <button type="button" class="btn btn-sm sidebar-toggle-btn" id="sidebar-toggle" aria-label="展开目录">☰ 目录</button>
      <a class="brand-link" href="./index.html">← 真题总览</a>
      <span class="chip chip-primary">{year} 年</span>
      <span class="chip {status_chip_cls}">{status_label}</span>
    </div>
    <div class="topbar-right">
      <div class="seg-group" role="group" aria-label="学习模式">
        <button type="button" class="seg-btn active" data-mode="study">精读模式</button>
        <button type="button" class="seg-btn" data-mode="quiz">刷题模式</button>
      </div>
      <div class="seg-group" role="group" aria-label="句法视图">
        <button type="button" class="seg-btn" data-syntax-view="plain">原句</button>
        <button type="button" class="seg-btn" data-syntax-view="backbone">主干高亮</button>
        <button type="button" class="seg-btn active" data-syntax-view="full">全成分着色</button>
      </div>
      <button type="button" class="btn btn-sm" id="theme-toggle">☾ 深色</button>
    </div>
  </header>

  <div class="exam-layout">
    <aside class="sidebar" id="sidebar" aria-label="章节目录">
      <div class="progress-card">
        <div style="font-size:0.82rem;font-weight:700">学习进度（自动保存）</div>
        <div class="progress-bar-track"><div class="progress-bar-fill" id="read-progress-fill" style="width:0%"></div></div>
        <div class="stats-row"><span id="read-progress-text">0 / 0 板块已读</span></div>
        <div class="stats-row"><span id="quiz-stats-text">已答 0/0</span></div>
      </div>

      <div class="sidebar-title">试卷板块</div>
      <ul class="toc-list" id="toc-list"></ul>

      <div class="sidebar-title">本卷语法专题</div>
      <div class="grammar-mini-list" id="sidebar-grammar-list"></div>
    </aside>

    <main class="exam-main">
      {draft_banner}
      <div class="exam-hero">
        <h1>{_esc(title)}</h1>
        <div class="hero-meta">
          <span class="chip chip-primary">{_esc(era_label)}</span>
          <span class="chip">答案来源：{_esc(answer_source)}</span>
          <span class="chip">完全离线单文件 · 进度存于浏览器本地</span>
          <span class="chip chip-accent">语法专题</span>
          <span class="chip chip-accent">熟词僻义</span>
        </div>
      </div>

      <div class="syntax-legend" id="syntax-legend"></div>
      <div id="sections-container"></div>

      <section class="section-card" id="vocab-panel">
        <div class="section-header">
          <div>
            <h2>本卷重难点词汇</h2>
            <div style="font-size:0.83rem;color:var(--text-soft)">按类别筛选或检索英文词条、中文释义，点击句子编号跳回原文。</div>
          </div>
        </div>
        <div class="vocab-toolbar">
          <input type="search" class="search-input" id="vocab-search" placeholder="搜索英文词汇、熟词僻义或中文释义...">
          <button type="button" class="chip chip-btn active" data-vocab-filter="all">全部</button>
          <button type="button" class="chip chip-btn" data-vocab-filter="rare_meaning">熟词僻义</button>
          <button type="button" class="chip chip-btn" data-vocab-filter="collocation">固定搭配</button>
          <button type="button" class="chip chip-btn" data-vocab-filter="confusable">易混辨析</button>
          <button type="button" class="chip chip-btn" data-vocab-filter="writing_phrase">写作亮点</button>
          <button type="button" class="chip chip-btn" data-vocab-filter="non_core">仅看未在基础词库</button>
        </div>
        <div class="vocab-grid" id="vocab-grid"></div>
      </section>
    </main>
  </div>

  <div class="vocab-popover hidden" id="vocab-popover" role="dialog" aria-label="词汇释义弹窗"></div>
  <div class="drawer-backdrop hidden" id="drawer-backdrop"></div>
  <aside class="grammar-drawer hidden" id="grammar-drawer" role="dialog" aria-label="语法专题抽屉">
    <div class="drawer-header">
      <div id="drawer-title" style="font-weight:800;font-size:1.05rem">语法专题</div>
      <button type="button" class="btn btn-sm" id="drawer-close" aria-label="关闭抽屉">关闭 ×</button>
    </div>
    <div class="drawer-body" id="drawer-body"></div>
  </aside>

  <div class="toast" id="toast" role="status" aria-live="polite"></div>

  <noscript>
    <div style="max-width:720px;margin:1rem auto;padding:1rem;border:1px solid #c8bba4;background:#fff3d1">
      本页面需要启用 JavaScript 以提供语法专题抽屉、刷题模式判分与词汇弹窗交互。
    </div>
  </noscript>

  <script id="exam-data" type="application/json">{payload_json}</script>
  <script>{_EXAM_JS}</script>
</body>
</html>
"""


def _render_year_card_html(entry: dict[str, Any]) -> str:
    year = int(entry["year"])
    era_short = "早期" if year <= 2004 else "现代"
    if entry.get("completed"):
        href = _esc(entry["href"])
        status_cls = "chip-warning" if entry.get("isDraftMissingAnswers") else "chip-success"
        status_label = "待核对答案" if entry.get("isDraftMissingAnswers") else _esc(entry.get("status", "reviewed"))
        era_tag = _esc(entry.get("format_era", ""))
        return (
            f'<a class="year-card completed" href="{href}">'
            f'<div style="display:flex;align-items:baseline;justify-content:space-between;gap:0.35rem">'
            f'<span class="year-num">{year}</span>'
            f'<span class="chip {status_cls}">{status_label}</span>'
            f"</div>"
            f'<div style="font-size:0.75rem;color:var(--text-faint)">{era_short} · {era_tag}</div>'
            f'<div class="year-stats">'
            f'<span>题量 {int(entry.get("questionCount", 0))}</span>'
            f'<span>长难句 {int(entry.get("complexSentenceCount", 0))}</span>'
            f'<span>词汇 {int(entry.get("vocabCount", 0))}</span>'
            f"</div>"
            f"</a>"
        )
    return (
        f'<div class="year-card pending" aria-disabled="true">'
        f'<div style="display:flex;align-items:baseline;justify-content:space-between;gap:0.35rem">'
        f'<span class="year-num">{year}</span>'
        f'<span class="chip">待整理</span>'
        f"</div>"
        f'<div style="font-size:0.75rem;color:var(--text-faint)">{era_short} · 暂未生成</div>'
        f'<div class="year-stats"><span>敬请期待</span></div>'
        f"</div>"
    )


def render_index_html(
    *,
    year_entries: list[dict[str, Any]],
    grammar_categories: list[str],
    grammar_card_count: int,
    vocab_entry_count: int,
    completed_count: int,
    payload_json: str,
) -> str:
    """Render the standalone offline index.html covering 2001–2024 matrix, grammar & vocab."""
    year_cards_html = "\n".join(_render_year_card_html(item) for item in year_entries)
    cat_buttons = "\n".join(
        f'<button type="button" class="chip chip-btn" data-grammar-cat="{_esc(cat)}">{_esc(cat)}</button>'
        for cat in grammar_categories
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>考研英语一真题交互精读总览 (2001–2024)</title>
  <style>{_COMMON_CSS}{_INDEX_CSS}</style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-left">
      <span class="brand-link">考研英语一真题交互精读库</span>
      <a class="btn btn-sm" href="#matrix-section">历年矩阵</a>
      <a class="btn btn-sm" href="#grammar-section">语法专题</a>
      <a class="btn btn-sm" href="#vocab-section">词汇检索</a>
    </div>
    <div class="topbar-right">
      <span class="chip chip-primary">2001–2024 共 24 年</span>
      <button type="button" class="btn btn-sm" id="theme-toggle">☾ 深色</button>
    </div>
  </header>

  <main class="index-main">
    <section class="index-hero">
      <h1>考研英语一历年真题交互精读总览</h1>
      <p>完全离线单文件架构，零外部网络请求；涵盖 24 年进度矩阵、跨年语法专题例句聚合与重难点词汇检索（含熟词僻义标记）。</p>
      <div class="hero-stats">
        <div class="stat-pill"><strong>{completed_count}</strong> / 24 年已完成</div>
        <div class="stat-pill"><strong>{grammar_card_count}</strong> 个语法专题</div>
        <div class="stat-pill"><strong>{vocab_entry_count}</strong> 条跨年重难点词</div>
      </div>
    </section>

    <section class="index-section" id="matrix-section">
      <h2>历年真题进度矩阵（2001–2024）</h2>
      <p class="section-desc">已完成年份可直接点击进入交互精读；标为“待整理”的年份不含跳转链接。</p>
      <div class="year-grid">
        {year_cards_html}
      </div>
    </section>

    <section class="index-section" id="grammar-section">
      <h2>语法专题浏览器</h2>
      <p class="section-desc">按类别筛选或检索语法规则，自动聚合所有已完成年份中的真题原句并支持一键跳转精读。</p>
      <div class="filter-bar">
        <input type="search" class="search-input" id="grammar-search" placeholder="搜索语法标题、公式、口诀或规则...">
        <button type="button" class="chip chip-btn active" data-grammar-cat="all">全部</button>
        {cat_buttons}
      </div>
      <div class="grammar-browser-layout">
        <div class="grammar-list" id="grammar-list"></div>
        <div class="grammar-detail-panel" id="grammar-detail-panel"></div>
      </div>
    </section>

    <section class="index-section" id="vocab-section">
      <h2>重难点词汇检索引擎</h2>
      <p class="section-desc">支持英文词条或中文释义实时检索，按跨年出现年份数与总频次排序，标注是否命中基础核心词库。</p>
      <div class="filter-bar">
        <input type="search" class="search-input" id="vocab-search" placeholder="输入英文单词/短语或中文释义...">
        <button type="button" class="chip chip-btn active" data-vocab-filter="all">全部</button>
        <button type="button" class="chip chip-btn" data-vocab-filter="rare_meaning">熟词僻义</button>
        <button type="button" class="chip chip-btn" data-vocab-filter="collocation">固定搭配</button>
        <button type="button" class="chip chip-btn" data-vocab-filter="confusable">易混辨析</button>
        <button type="button" class="chip chip-btn" data-vocab-filter="non_core">未在基础词库</button>
        <span class="chip" id="vocab-result-count"></span>
      </div>
      <div class="vocab-results" id="vocab-results"></div>
    </section>
  </main>

  <script id="index-data" type="application/json">{payload_json}</script>
  <script>{_INDEX_JS}</script>
</body>
</html>
"""
