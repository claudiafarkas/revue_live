"""xhtml2pdf-compatible CSS for Revue report PDFs (CSS 2.1 subset only)."""

PDF_STYLES = """
/* ── Page templates ── */
@page cover {
  size: letter portrait;
  margin: 48pt 48pt 48pt 48pt;
}

@page toc {
  size: letter portrait;
  margin: 48pt 48pt 48pt 48pt;
}

@page content {
  size: letter portrait;
  margin: 0;
  @frame header_frame {
    -pdf-frame-content: header_content;
    top: 28pt;
    left: 46pt;
    right: 46pt;
    height: 26pt;
  }
  @frame footer_frame {
    -pdf-frame-content: footer_content;
    left: 46pt;
    right: 46pt;
    bottom: 24pt;
    height: 22pt;
  }
  @frame content_frame {
    top: 62pt;
    left: 46pt;
    right: 46pt;
    bottom: 52pt;
  }
}

* { box-sizing: border-box; }

body {
  margin: 0;
  padding: 0;
  color: #1d2a26;
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.45;
  background-color: #ffffff;
}

h1, h2, h3, h4 {
  font-family: PTSerif, Georgia, serif;
  font-weight: normal;
  color: #1d2a26;
  margin: 0;
  padding: 0;
}

p, ul, ol, pre { margin: 0; padding: 0; }

.serif { font-family: PTSerif, Georgia, serif; }
.sans { font-family: PTSans, Helvetica, Arial, sans-serif; }
.bold { font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif; font-weight: bold; }
.serif-bold { font-family: PTSerif-Bold, PTSerif, Georgia, serif; font-weight: bold; }

/* ── Running header / footer ── */
.frame-header-table { width: 100%; border-collapse: collapse; border-bottom: 1px solid #e0dace; }
.frame-header-logo { width: 18pt; height: 18pt; vertical-align: middle; }
.frame-header-wordmark {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 8pt;
  text-transform: uppercase;
  color: #9aada8;
  vertical-align: middle;
  padding-left: 6pt;
}
.frame-footer-table { width: 100%; border-collapse: collapse; border-top: 1px solid #e0dace; }
.frame-footer-left {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 7.5pt;
  text-transform: uppercase;
  color: #9aada8;
  padding-top: 4pt;
}
.frame-footer-right {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 7.5pt;
  color: #9aada8;
  text-align: right;
  padding-top: 4pt;
}

/* ── Cover page ── */
.cover-sheet { page: cover; }
.toc-sheet { page: toc; page-break-before: always; }
.content-sheet { page: content; page-break-before: always; }

.cover-lockup-table { width: 100%; border-collapse: collapse; margin-bottom: 16pt; }
.cover-logo { width: 28pt; height: auto; vertical-align: middle; }
.cover-wordmark {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 10pt;
  text-transform: uppercase;
  color: #5d7767;
  vertical-align: middle;
  padding-left: 8pt;
}
.cover-title {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 28pt;
  color: #1d2a26;
  margin: 0 0 10pt 0;
}

.cover-meta { margin-bottom: 24pt; }
.cover-meta-line {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.25;
  color: #1d2a26;
  text-align: left;
  margin: 0 0 2pt 0;
}

/* ── At a Glance ── */
.glance-section {
  margin-top: 12pt;
  margin-bottom: 0;
}
.glance-heading {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 20pt;
  color: #1d2a26;
  margin: 0;
  padding: 0;
}
.glance-subtitle {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 10pt;
  color: #5e6a66;
  margin: 0 0 10pt 0;
  padding: 0;
}
.glance-table {
  width: 100%;
  border-collapse: collapse;
}
.glance-table td {
  padding: 4pt 8pt 4pt 0;
  border-bottom: 1px solid #e0dace;
  font-size: 11pt;
  vertical-align: top;
}
.glance-table tr:last-child td { border-bottom: none; }
.glance-key {
  width: 26%;
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  font-weight: bold;
  color: #1d2a26;
  padding-right: 8pt;
}
.glance-val { color: #1d2a26; }
.glance-row-highlight td { background-color: transparent; }
.glance-row-highlight .glance-val {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 13pt;
  color: #1d2a26;
}

/* ── Table of Contents ── */
.toc-heading {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 20pt;
  color: #1d2a26;
  margin: 0 0 12pt 0;
}
.toc-table {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 12pt;
}
.toc-table td {
  padding: 2pt 0;
  vertical-align: bottom;
}
.toc-row-main td {
  padding-top: 4pt;
  padding-bottom: 4pt;
  border-bottom: 1px solid #d0c8bc;
}
.toc-row-main-gap td {
  padding-top: 18pt;
}
.toc-row-main-first td {
  padding-top: 0;
}
.toc-row-child td {
  padding-top: 1pt;
  padding-bottom: 1pt;
  border-bottom: none;
}
.toc-row-child-last td {
  padding-bottom: 10pt;
}
.toc-num {
  width: 32pt;
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  color: #5d7767;
  vertical-align: top;
}
.toc-row-child .toc-num {
  width: 32pt;
  padding: 0;
}
.toc-name-main {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 14pt;
  color: #1d2a26;
  padding-right: 8pt;
}
.toc-name-child {
  font-family: PTSerif, Georgia, serif;
  font-style: italic;
  font-size: 14pt;
  color: #1d2a26;
  padding-left: 22pt;
  padding-right: 8pt;
}
.toc-roman {
  font-family: PTSerif, Georgia, serif;
  font-style: italic;
  font-size: 14pt;
  color: #1d2a26;
  padding-right: 4pt;
}
.toc-page {
  width: 28pt;
  text-align: right;
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 9pt;
  color: #5e6a66;
}

/* ── Content sections ── */
.section-page { page-break-before: always; padding-top: 0; }
.section-page-first { padding-top: 0; }

.major-section { margin-bottom: 0; padding-top: 28pt; }
.section-page-first .major-section { padding-top: 0; }
.content-block { margin-top: 0; page-break-inside: avoid; }
.content-block-flow { margin-top: 0; }

.tab-heading {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 24pt;
  color: #1d2a26;
  margin: 0;
  padding: 0;
  line-height: 1.1;
}
.section-rule {
  border-top: 2px solid #5d7767;
  margin: 0;
  padding: 0;
  height: 0;
}
.subsection-heading {
  font-family: PTSerif, Georgia, serif;
  font-style: italic;
  font-size: 16pt;
  color: #1d2a26;
  margin: 14pt 0 0 0;
  padding: 0;
}
.section-body-plain {
  padding: 0;
  margin: 0;
  vertical-align: top;
}

.block-lede {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 10.5pt;
  color: #5e6a66;
  line-height: 1.45;
  margin: 8pt 0 0 0;
}

.inline-label {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-weight: bold;
  color: #1d2a26;
}

/* ── Score table ── */
.score-table { width: 100%; border-collapse: collapse; margin: 0; }
.score-table td {
  width: 33%;
  padding: 10pt 12pt;
  vertical-align: top;
  border: 1px solid #d8d0c4;
}
.score-cell-input { background-color: #faf8f4; }
.score-cell-result { background-color: #eaefe7; border-color: #c8d4c0; }
.score-number {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 26pt;
  color: #1d2a26;
  line-height: 1;
  margin: 0 0 4pt 0;
}
.score-number-secondary {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 18pt;
  color: #5d7767;
  line-height: 1;
  margin: 0 0 4pt 0;
}
.score-label {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 8.5pt;
  text-transform: uppercase;
  color: #5e6a66;
  margin: 0 0 4pt 0;
}
.score-caption {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 9pt;
  color: #7d9587;
  line-height: 1.35;
  margin: 0;
}

.fit-scoring-table { width: 100%; border-collapse: collapse; margin: 0; }
.fit-scoring-overall {
  width: 28%;
  padding: 10pt 12pt;
  vertical-align: top;
  border: 1px solid #d8d0c4;
  background-color: #eaefe7;
}
.fit-scoring-metrics {
  width: 72%;
  vertical-align: top;
  padding: 0;
}
.fit-scoring-metrics-table { width: 100%; border-collapse: collapse; }
.fit-scoring-metric {
  padding: 10pt 12pt;
  border: 1px solid #d8d0c4;
  border-left: none;
  background-color: #faf8f4;
}
.fit-scoring-metric-last { border-top: none; }
.fit-metric-top {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 10pt;
  color: #1d2a26;
  margin: 0 0 4pt 0;
}
.fit-metric-top strong {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 20pt;
  float: right;
}
.rec-why-line {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 10pt;
  color: #5e6a66;
}
.bullet-list-nested {
  margin-top: 3pt;
  margin-left: 14pt;
}
.tool-status {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 10pt;
  color: #5d7767;
  font-weight: normal;
}

.verdict {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.45;
  color: #1d2a26;
  margin: 8pt 0 0 0;
}

.subsection-title {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 13pt;
  color: #1d2a26;
  margin: 0 0 5pt 0;
}
.subsection-label {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 9pt;
  text-transform: uppercase;
  color: #5d7767;
  margin: 0 0 4pt 0;
}
.body-text {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.45;
  color: #1d2a26;
  margin: 0 0 8pt 0;
}
.body-text-tight { margin: 0 0 3pt 0; }
.body-text-last { margin-bottom: 0; }
.body-text-muted {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 10pt;
  color: #5e6a66;
  line-height: 1.4;
  margin: 0 0 4pt 0;
}

.bullet-list { margin: 2pt 0 6pt 16pt; padding: 0; }
.bullet-list li { margin-bottom: 2pt; line-height: 1.4; font-size: 11pt; }
.bullet-list-tight { margin: 2pt 0 4pt 16pt; }
.bullet-list-tight li { margin-bottom: 1pt; }
.bullet-list-compact li { margin-bottom: 2pt; }
.bullet-list-posting { margin: 2pt 0 4pt 16pt; }
.bullet-list-posting li { margin-bottom: 1pt; line-height: 1.4; font-size: 11pt; }

.takeaway-block { margin-bottom: 12pt; }
.takeaway-subheading {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 13pt;
  color: #1d2a26;
  margin: 0 0 4pt 0;
}
.keyword-line {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.45;
  color: #1d2a26;
  margin: 0;
}

.nested-item { margin-bottom: 6pt; }
.nested-item-title {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  font-weight: bold;
  color: #1d2a26;
  margin: 6pt 0 2pt 0;
}

.mono-doc {
  font-family: Courier, Courier New, monospace;
  font-size: 10pt;
  line-height: 1.4;
  color: #1d2a26;
}

.content-panel {
  background-color: #faf8f4;
  border: 1px solid #e0dace;
  padding: 10pt 12pt;
  margin-bottom: 8pt;
}
.panel-item-title {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  color: #1d2a26;
  margin: 0 0 4pt 0;
}

.panel-table { width: 100%; border-collapse: collapse; margin-top: 6pt; }
.panel-table td {
  width: 50%;
  vertical-align: top;
  padding: 8pt 10pt;
  background-color: #faf8f4;
  border: 1px solid #e0dace;
}
.track-value {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 15pt;
  color: #1d2a26;
  margin: 0 0 3pt 0;
}

.fit-band-table {
  width: 100%;
  border-collapse: collapse;
  margin: 6pt 0 8pt 0;
  font-size: 10pt;
}
.fit-band-table th,
.fit-band-table td {
  border: 1px solid #d8d0c4;
  padding: 5pt 7pt;
  text-align: left;
  vertical-align: top;
}
.fit-band-table th {
  background-color: #f0ebe3;
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 8.5pt;
  text-transform: uppercase;
  color: #5d7767;
}
.fit-band-active td { background-color: #eaefe7; }

.recruiter-score-num {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 28pt;
  color: #1d2a26;
  line-height: 1;
}
.recruiter-score-label {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  color: #5d7767;
}

.signal-table { width: 100%; border-collapse: collapse; margin-top: 6pt; }
.signal-table td { padding: 4pt 0; border-bottom: 1px solid #ece6dc; vertical-align: top; }
.signal-table tr:last-child td { border-bottom: none; }
.signal-label-cell {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 10.5pt;
  width: 70%;
}
.signal-score-cell {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 16pt;
  text-align: right;
  width: 30%;
}

.rewrite-tag {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 8pt;
  text-transform: uppercase;
  color: #5d7767;
  margin-right: 5pt;
}
.rewrite-why {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 10.5pt;
  color: #5e6a66;
  line-height: 1.45;
  margin-top: 2pt;
}

.role-family {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 13pt;
  color: #1d2a26;
  margin: 0 0 6pt 0;
}
.path-title {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 12pt;
  font-style: italic;
  color: #1d2a26;
  margin: 0 0 4pt 0;
}
.interview-path { margin-bottom: 10pt; }

.source-block { margin-top: 16pt; }
.source-block-first { margin-top: 0; }
.source-prose {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.45;
  color: #1d2a26;
}
.doc-section { margin-bottom: 10pt; }
.doc-subheading {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 11.5pt;
  color: #1d2a26;
  margin: 8pt 0 4pt 0;
}
.doc-paragraph {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.45;
  color: #1d2a26;
  margin: 0 0 4pt 0;
}

.ats-resume-doc {
  padding: 0;
  margin-top: 0;
  border: none;
  background-color: transparent;
}
.ats-section { margin-bottom: 10pt; }
.ats-section-title {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 12.5pt;
  color: #1d2a26;
  margin: 0 0 6pt 0;
}
.ats-paragraph {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.45;
  color: #1d2a26;
  margin: 0 0 4pt 0;
}

.divider { border-top: 1px solid #ece6dc; margin: 14pt 0; height: 0; }
.unlock-note {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 10.5pt;
  color: #5e6a66;
  margin-top: 4pt;
}
"""
