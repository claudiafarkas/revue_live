"""xhtml2pdf-compatible CSS for Revue report PDFs (CSS 2.1 subset only)."""

PDF_STYLES = """
/* ── Page templates ── */
@page cover {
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
  line-height: 1.55;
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
.content-sheet { page: content; page-break-before: always; }

.cover-lockup-table { width: 100%; border-collapse: collapse; margin-bottom: 20pt; }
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
  margin: 0 0 18pt 0;
}

.meta-table {
  width: 55%;
  border-collapse: collapse;
  margin-bottom: 20pt;
  border: 1px solid #d8d0c4;
  background-color: #faf8f4;
}
.meta-table td {
  padding: 6pt 10pt;
  border-bottom: 1px solid #e8e2d8;
  font-size: 10.5pt;
  vertical-align: top;
}
.meta-table tr:last-child td { border-bottom: none; }
.meta-key {
  width: 38%;
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 8.5pt;
  text-transform: uppercase;
  color: #5e6a66;
}
.meta-val { color: #1d2a26; }

.glance-heading {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 9pt;
  text-transform: uppercase;
  color: #5d7767;
  margin: 0 0 8pt 0;
}
.glance-table {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 22pt;
  border: 1px solid #d8d0c4;
}
.glance-table td {
  padding: 8pt 10pt;
  border-bottom: 1px solid #e8e2d8;
  font-size: 11pt;
  vertical-align: top;
}
.glance-table tr:last-child td { border-bottom: none; }
.glance-key {
  width: 28%;
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 9pt;
  text-transform: uppercase;
  color: #5e6a66;
}
.glance-val { color: #1d2a26; }
.glance-row-highlight td { background-color: #e4ede8; }
.glance-row-highlight .glance-val {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 13pt;
  color: #1d2a26;
}

.toc-heading {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 18pt;
  color: #1d2a26;
  margin: 0 0 12pt 0;
}
.toc-table {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 12pt;
}
.toc-table td {
  padding: 4pt 0;
  vertical-align: bottom;
  border-bottom: 1px dotted #d0c8bc;
}
.toc-table tr:last-child td { border-bottom: none; }
.toc-num {
  width: 28pt;
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 9pt;
  color: #9aada8;
}
.toc-name-main {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 12pt;
  color: #1d2a26;
  padding-right: 8pt;
}
.toc-name-child {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 10pt;
  color: #5e6a66;
  padding-left: 16pt;
  padding-right: 8pt;
}
.toc-page {
  width: 28pt;
  text-align: right;
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 9pt;
  color: #5e6a66;
}

/* ── Content sections ── */
.section-page { page-break-before: always; padding-top: 4pt; }
.section-page-first { padding-top: 0; }

.content-block { margin-top: 14pt; page-break-inside: avoid; }
.content-block-flow { margin-top: 14pt; }

.section-head-table { width: 100%; border-collapse: collapse; }
.section-head-cell-main {
  background-color: #5d7767;
  color: #fffdf9;
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 15pt;
  font-weight: bold;
  padding: 10pt 12pt;
}
.section-head-cell {
  background-color: #5d7767;
  color: #fffdf9;
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 10.5pt;
  font-weight: bold;
  text-transform: uppercase;
  padding: 8pt 12pt;
}
.section-body-table { width: 100%; border-collapse: collapse; border: 1px solid #d8d0c4; border-top: none; }
.section-body-cell {
  background-color: #fffdf9;
  padding: 12pt 14pt;
  vertical-align: top;
}

.block-lede {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 10.5pt;
  color: #5e6a66;
  line-height: 1.55;
  margin: 0;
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
.score-cell-result { background-color: #e4ede8; border-color: #5d7767; }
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
  line-height: 1.4;
  margin: 0;
}

.verdict {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.55;
  color: #1d2a26;
  margin: 10pt 0 0 0;
}

.subsection-title {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 12pt;
  color: #1d2a26;
  margin: 0 0 7pt 0;
}
.subsection-label {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 9pt;
  text-transform: uppercase;
  color: #5d7767;
  margin: 0 0 6pt 0;
}
.body-text {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.55;
  color: #1d2a26;
  margin: 0 0 8pt 0;
}
.body-text-last { margin-bottom: 0; }

.bullet-list { margin: 4pt 0 10pt 16pt; padding: 0; }
.bullet-list li { margin-bottom: 5pt; line-height: 1.5; font-size: 11pt; }
.bullet-list-compact li { margin-bottom: 3pt; }
.bullet-list-posting { margin: 3pt 0 6pt 16pt; }
.bullet-list-posting li { margin-bottom: 2pt; line-height: 1.45; font-size: 11pt; }

.chip-row { margin: 0 0 8pt 0; line-height: 2.4; }
.chip {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 10pt;
  color: #1d2a26;
  background-color: #f0ebe3;
  border: 1px solid #d8d0c4;
  padding: 3pt 8pt;
  margin-right: 6pt;
  white-space: nowrap;
}

.takeaway-block { margin-bottom: 10pt; }
.takeaway-panel {
  background-color: #faf8f4;
  padding: 8pt 10pt;
  margin-top: 4pt;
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
  margin: 8pt 0 10pt 0;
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
.fit-band-active td { background-color: #e4ede8; }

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

.signal-table { width: 100%; border-collapse: collapse; margin-top: 8pt; }
.signal-table td { padding: 5pt 0; border-bottom: 1px solid #ece6dc; vertical-align: top; }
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

.numbered-item { margin-top: 10pt; padding-top: 10pt; border-top: 1px solid #ece6dc; }
.numbered-item-title {
  font-family: PTSans-Bold, PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  color: #1d2a26;
  margin: 0 0 5pt 0;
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
  line-height: 1.55;
  margin-top: 5pt;
}

.role-family {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 13pt;
  color: #1d2a26;
  margin: 0 0 8pt 0;
}
.jd-role {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 14pt;
  color: #1d2a26;
  margin: 0 0 8pt 0;
}

.source-block { margin-top: 14pt; }
.source-block-first { margin-top: 0; }
.source-block-title {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 13pt;
  color: #1d2a26;
  margin: 0 0 10pt 0;
}
.source-prose {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.65;
  color: #1d2a26;
}
.doc-section { margin-bottom: 14pt; }
.doc-section-title {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 12pt;
  color: #1d2a26;
  margin: 0 0 8pt 0;
}
.doc-subheading {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 11.5pt;
  color: #1d2a26;
  margin: 10pt 0 6pt 0;
}
.doc-paragraph {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.65;
  color: #1d2a26;
  margin: 0 0 9pt 0;
}

.ats-resume-doc {
  background-color: #faf8f4;
  border: 1px solid #d8d0c4;
  padding: 12pt 14pt;
  margin-top: 8pt;
}
.ats-section { margin-bottom: 14pt; }
.ats-section-title {
  font-family: PTSerif-Bold, PTSerif, Georgia, serif;
  font-size: 12.5pt;
  color: #1d2a26;
  margin: 0 0 8pt 0;
}
.ats-paragraph {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 11pt;
  line-height: 1.65;
  color: #1d2a26;
  margin: 0 0 9pt 0;
}

.divider { border-top: 1px solid #ece6dc; margin: 14pt 0; height: 0; }
.unlock-note {
  font-family: PTSans, Helvetica, Arial, sans-serif;
  font-size: 10.5pt;
  color: #5e6a66;
  margin-top: 6pt;
}
"""
