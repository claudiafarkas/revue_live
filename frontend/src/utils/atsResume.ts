import type { RewriteEntry } from '../components/report/RewriteTab';

export type RecruiterGlanceScore = {
  overall: number;
  label: 'Needs work' | 'Fair' | 'Strong' | 'Excellent';
  headline: string;
  signals: Array<{ label: string; score: number; note: string }>;
};

export type RecruiterDeepDive = {
  summary: string;
  sections: Array<{ title: string; assessment: string; fix: string }>;
};

export type AtsResumeResult = {
  glance: RecruiterGlanceScore;
  deepDive: RecruiterDeepDive;
  atsResumeText: string;
  keywordsAdded: string[];
  formattingNotes: string[];
};

function clampScore(value: number): number {
  return Math.max(0, Math.min(100, Math.round(value)));
}

function scoreLabel(score: number): RecruiterGlanceScore['label'] {
  if (score >= 85) return 'Excellent';
  if (score >= 70) return 'Strong';
  if (score >= 50) return 'Fair';
  return 'Needs work';
}

function extractResumeSections(resumeText: string): Array<{ title: string; body: string }> {
  const lines = resumeText.split('\n');
  const sections: Array<{ title: string; body: string }> = [];
  let currentTitle = 'Profile';
  let buffer: string[] = [];

  function flush() {
    const body = buffer.join('\n').trim();
    if (body) {
      sections.push({ title: currentTitle, body });
    }
    buffer = [];
  }

  for (const line of lines) {
    const trimmed = line.trim();
    const isHeading =
      trimmed.length > 0 &&
      trimmed.length <= 48 &&
      /^[A-Z][A-Za-z/&\s]+$/.test(trimmed) &&
      !trimmed.endsWith('.');

    if (isHeading && buffer.length > 0) {
      flush();
      currentTitle = trimmed;
      continue;
    }

    if (isHeading && buffer.length === 0) {
      currentTitle = trimmed;
      continue;
    }

    buffer.push(line);
  }

  flush();

  if (!sections.length && resumeText.trim()) {
    sections.push({ title: 'Experience', body: resumeText.trim() });
  }

  return sections;
}

function applyRewriteToText(resumeText: string, rewrite: RewriteEntry): string {
  if (!resumeText.includes(rewrite.before)) {
    return resumeText;
  }
  return resumeText.replace(rewrite.before, rewrite.after);
}

function buildAtsSummary(input: {
  primaryRole: string | null;
  matchedKeywords: string[];
  missingKeywords: string[];
}): string {
  const role = input.primaryRole || 'Target Role';
  const strengths = input.matchedKeywords.slice(0, 4);
  const strengthLabel = strengths.length ? strengths.join(', ') : 'cross-functional delivery';

  return [
    `${role} with demonstrated strength in ${strengthLabel}.`,
    'Delivers measurable outcomes across stakeholder-facing analytics and execution workflows.',
    input.missingKeywords.length
      ? `Positioned to grow impact in ${input.missingKeywords.slice(0, 3).join(', ')}.`
      : 'Ready to contribute from day one with posting-aligned language and quantified results.',
  ].join(' ');
}

export function buildAtsResumeResult(input: {
  resumeText: string;
  rewrites: RewriteEntry[];
  matchedKeywords: string[];
  missingKeywords: string[];
  primaryRole: string | null;
  fitLabel: string;
}): AtsResumeResult | null {
  const resumeText = input.resumeText.trim();
  if (!resumeText) {
    return null;
  }

  let workingText = resumeText;
  for (const rewrite of input.rewrites) {
    workingText = applyRewriteToText(workingText, rewrite);
  }

  const keywordsAdded = input.missingKeywords
    .filter((keyword) => !workingText.toLowerCase().includes(keyword.toLowerCase()))
    .slice(0, 6);

  const atsSummary = buildAtsSummary(input);
  const sections = extractResumeSections(workingText);
  const experienceSection = sections.find((section) => /experience|work history/i.test(section.title));
  const skillsSection = sections.find((section) => /skills|technical/i.test(section.title));

  const keywordCoverage = input.matchedKeywords.length + keywordsAdded.length;
  const keywordScore = clampScore(42 + keywordCoverage * 6 + input.rewrites.length * 4);
  const impactScore = clampScore(
    35 + (workingText.match(/\d+%|\$\d|saved|improved|reduced|increased/gi) || []).length * 8,
  );
  const scanScore = clampScore(50 + (atsSummary.length < 320 ? 18 : 8) + (experienceSection ? 16 : 0));
  const overall = clampScore((keywordScore + impactScore + scanScore) / 3);

  const glance: RecruiterGlanceScore = {
    overall,
    label: scoreLabel(overall),
    headline: `A recruiter would likely read this as a ${input.fitLabel.toLowerCase()} fit for ${input.primaryRole || 'the target role'} in the first pass.`,
    signals: [
      {
        label: '6-second scan',
        score: scanScore,
        note: scanScore >= 70 ? 'Role story is visible above the fold.' : 'Role family and impact are buried below the fold.',
      },
      {
        label: 'Keyword alignment',
        score: keywordScore,
        note:
          keywordsAdded.length > 0
            ? `ATS would still miss ${keywordsAdded.slice(0, 3).join(', ')} unless added explicitly.`
            : 'Posting keywords are represented in the revised draft.',
      },
      {
        label: 'Impact evidence',
        score: impactScore,
        note:
          impactScore >= 70
            ? 'Quantified outcomes are easy to spot.'
            : 'Bullets describe responsibilities more than measurable outcomes.',
      },
    ],
  };

  const deepDive: RecruiterDeepDive = {
    summary:
      overall >= 70
        ? 'After a deeper read, this version is interview-worthy with clearer posting overlap and stronger proof density.'
        : 'After a deeper read, a recruiter would still want more direct evidence for the target role requirements.',
    sections: [
      {
        title: 'Summary / headline',
        assessment: atsSummary.length > 220 ? 'Summary is informative but dense for a fast scan.' : 'Summary is concise and role-led.',
        fix: `Open with ${input.primaryRole || 'target role'} and one metric-backed outcome in the first sentence.`,
      },
      {
        title: 'Experience bullets',
        assessment: experienceSection
          ? `${experienceSection.body.split('\n').filter((line) => line.trim().startsWith('-') || line.trim().startsWith('•')).length || 'Several'} bullets available for review.`
          : 'Experience section structure is hard to parse quickly.',
        fix: 'Put the three strongest posting-aligned bullets first in your most recent role.',
      },
      {
        title: 'Skills & ATS parsing',
        assessment: skillsSection
          ? 'Skills are separated, which helps ATS extraction.'
          : 'Skills are embedded in prose, which can reduce ATS recall.',
        fix:
          keywordsAdded.length > 0
            ? `Add a dedicated Skills section including ${keywordsAdded.slice(0, 4).join(', ')}.`
            : 'Keep a flat Skills section with posting keywords spelled exactly as used in the JD.',
      },
    ],
  };

  const skillsBlock =
    keywordsAdded.length > 0
      ? `\n\nSKILLS\n${[...input.matchedKeywords.slice(0, 8), ...keywordsAdded].join(' · ')}`
      : skillsSection
        ? `\n\n${skillsSection.title.toUpperCase()}\n${skillsSection.body}`
        : '';

  const atsResumeText = `SUMMARY\n${atsSummary}\n\n${sections
    .filter((section) => !/skills|technical/i.test(section.title))
    .map((section) => `${section.title.toUpperCase()}\n${section.body}`)
    .join('\n\n')}${skillsBlock}`.trim();

  const formattingNotes = [
    'Use a single-column layout with standard section headings (Summary, Experience, Skills).',
    'Avoid tables, text boxes, and graphics that ATS parsers commonly drop.',
    'Spell tools exactly as they appear in the job posting.',
    input.rewrites.length
      ? `${input.rewrites.length} premium rewrite${input.rewrites.length === 1 ? '' : 's'} applied in this ATS draft.`
      : 'No bullet rewrites were available, so this draft focuses on summary and keyword structure.',
  ];

  return {
    glance,
    deepDive,
    atsResumeText,
    keywordsAdded,
    formattingNotes,
  };
}
