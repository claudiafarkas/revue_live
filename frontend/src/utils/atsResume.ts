import type { RewriteEntry } from '../components/report/RewriteTab';

export type RecruiterGlanceScore = {
  overall: number;
  label: 'Needs work' | 'Fair' | 'Strong' | 'Excellent';
  headline: string;
  signals: Array<{ label: string; score: number; note: string }>;
};

export type DeepDiveScoreSection = {
  label: string;
  score: number;
  whatDrivesIt: string;
  focusNext: string;
};

export type DeepDiveResumeSection = {
  title: string;
  present: boolean;
  read: string;
  suggestion: string;
};

export type RecruiterDeepDive = {
  intro: string;
  scoreSections: DeepDiveScoreSection[];
  resumeSections: DeepDiveResumeSection[];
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

const KNOWN_SECTION_HEADING =
  /^(summary|profile|about me|about|objective|professional summary|experience|work history|employment|professional experience|education|academic|skills|technical skills|core competencies|tools|projects|portfolio|certifications|licenses|awards|honors|publications|volunteer|leadership|interests|references)/i;

function isLikelyPersonName(line: string): boolean {
  const trimmed = line.trim();
  if (!trimmed || trimmed.length > 56) {
    return false;
  }
  if (/[@|http|linkedin|github|\.com|\+|\d{3}|,\s*[A-Z]{2}\b/i.test(trimmed)) {
    return false;
  }
  if (KNOWN_SECTION_HEADING.test(trimmed)) {
    return false;
  }

  const words = trimmed.split(/\s+/).filter(Boolean);
  if (words.length < 2 || words.length > 5) {
    return false;
  }

  const titleCaseName = words.every((word) => /^[A-Z][a-z]+(?:-[A-Z][a-z]+)?$/.test(word) || /^[A-Z]\.?$/.test(word));
  if (titleCaseName) {
    return true;
  }

  const allCapsName =
    words.every((word) => /^[A-Z'.-]+$/.test(word)) &&
    trimmed === trimmed.toUpperCase() &&
    !/^(EXPERIENCE|EDUCATION|SKILLS|PROJECTS|SUMMARY|PROFILE)$/.test(trimmed);

  return allCapsName;
}

function isSectionHeading(line: string): boolean {
  const trimmed = line.trim();
  if (!trimmed || trimmed.length > 56 || trimmed.endsWith('.')) {
    return false;
  }
  if (isLikelyPersonName(trimmed)) {
    return false;
  }
  if (KNOWN_SECTION_HEADING.test(trimmed)) {
    return true;
  }

  return (
    trimmed === trimmed.toUpperCase() &&
    /^[A-Z][A-Z\s/&-]+$/.test(trimmed) &&
    trimmed.split(/\s+/).length <= 5 &&
    KNOWN_SECTION_HEADING.test(trimmed.replace(/\s+/g, ' '))
  );
}

function countBullets(text: string): number {
  return text
    .split('\n')
    .filter((line) => {
      const trimmed = line.trim();
      return trimmed.startsWith('-') || trimmed.startsWith('•') || trimmed.startsWith('*') || /^\d+[.)]\s/.test(trimmed);
    }).length;
}

function looksLikeSummaryProse(text: string): boolean {
  const trimmed = text.trim();
  if (!trimmed || trimmed.length < 32) {
    return false;
  }
  if (countBullets(trimmed) >= 2) {
    return false;
  }

  const lineCount = trimmed.split('\n').filter((line) => line.trim()).length;
  const sentenceCount = trimmed.split(/[.!?]+/).filter((part) => part.trim().length > 8).length;

  return sentenceCount >= 1 || (lineCount <= 4 && trimmed.length >= 48);
}

type ParsedSummary = {
  title: string;
  body: string;
  implicit: boolean;
};

type ResumeStructure = {
  nameLine: string | null;
  summary: ParsedSummary | null;
  sections: Array<{ title: string; body: string }>;
};

function normalizeSectionTitle(title: string): string {
  if (/^summary|profile|about|objective|professional summary/i.test(title)) {
    return 'Summary';
  }
  return title;
}

function parseResumeStructure(resumeText: string): ResumeStructure {
  const lines = resumeText.split('\n');
  let index = 0;
  let nameLine: string | null = null;

  while (index < lines.length && !lines[index].trim()) {
    index += 1;
  }

  if (index < lines.length && isLikelyPersonName(lines[index].trim())) {
    nameLine = lines[index].trim();
    index += 1;
  }

  let summary: ParsedSummary | null = null;
  const openingBuffer: string[] = [];

  while (index < lines.length) {
    const trimmed = lines[index].trim();
    if (!trimmed) {
      if (openingBuffer.length) {
        openingBuffer.push(lines[index]);
      }
      index += 1;
      continue;
    }
    if (isSectionHeading(trimmed)) {
      break;
    }
    openingBuffer.push(lines[index]);
    index += 1;
  }

  const openingBody = openingBuffer.join('\n').trim();
  if (looksLikeSummaryProse(openingBody)) {
    summary = {
      title: 'Summary',
      body: openingBody,
      implicit: true,
    };
  }

  const sections: Array<{ title: string; body: string }> = [];
  let currentTitle = '';
  let buffer: string[] = [];

  function flushSection() {
    const body = buffer.join('\n').trim();
    if (!currentTitle || !body) {
      buffer = [];
      return;
    }

    const normalizedTitle = normalizeSectionTitle(currentTitle);
    if (/^summary|profile|about|objective|professional summary/i.test(currentTitle)) {
      summary = {
        title: normalizedTitle,
        body,
        implicit: false,
      };
    } else {
      sections.push({ title: normalizedTitle, body });
    }
    buffer = [];
  }

  while (index < lines.length) {
    const trimmed = lines[index].trim();

    if (isSectionHeading(trimmed)) {
      flushSection();
      currentTitle = trimmed;
      index += 1;
      continue;
    }

    if (!currentTitle) {
      index += 1;
      continue;
    }

    buffer.push(lines[index]);
    index += 1;
  }

  flushSection();

  if (!summary && !sections.length && resumeText.trim()) {
    sections.push({ title: 'Experience', body: resumeText.trim() });
  }

  return { nameLine, summary, sections };
}

function extractResumeSections(resumeText: string): Array<{ title: string; body: string }> {
  const structure = parseResumeStructure(resumeText);
  const sections = [...structure.sections];
  if (structure.summary) {
    sections.unshift({ title: structure.summary.title, body: structure.summary.body });
  }
  return sections;
}

function findSection(sections: Array<{ title: string; body: string }>, pattern: RegExp) {
  return sections.find((section) => pattern.test(section.title));
}

function countQuantifiedLines(text: string): number {
  return text
    .split('\n')
    .filter((line) => /\d+%|\$\d|\d+\+|saved|improved|reduced|increased|decreased|grew|cut|boosted/i.test(line)).length;
}

function keywordHits(text: string, keywords: string[]): number {
  const lower = text.toLowerCase();
  return keywords.filter((keyword) => lower.includes(keyword.toLowerCase())).length;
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

function buildDeepDive(input: {
  glance: RecruiterGlanceScore;
  resumeText: string;
  workingText: string;
  structure: ResumeStructure;
  sections: Array<{ title: string; body: string }>;
  matchedKeywords: string[];
  missingKeywords: string[];
  keywordsAdded: string[];
  primaryRole: string | null;
}): RecruiterDeepDive {
  const {
    glance,
    resumeText,
    workingText,
    structure,
    sections,
    matchedKeywords,
    missingKeywords,
    keywordsAdded,
    primaryRole,
  } = input;
  const scanSignal = glance.signals.find((signal) => /6-second|scan/i.test(signal.label)) || glance.signals[0];
  const keywordSignal = glance.signals.find((signal) => /keyword/i.test(signal.label)) || glance.signals[1];
  const impactSignal = glance.signals.find((signal) => /impact/i.test(signal.label)) || glance.signals[2];

  const summary = structure.summary;
  const summaryBody = summary?.body || '';
  const hasSummary = Boolean(summaryBody.trim());
  const summaryLabel = summary?.implicit ? 'opening summary paragraph' : summary?.title.toLowerCase() || 'summary';

  const topChunk = workingText.slice(0, 650).toLowerCase();
  const roleNamedEarly = primaryRole ? topChunk.includes(primaryRole.toLowerCase()) : false;
  const skillsSection = findSection(sections, /skills|technical|competencies|tools/i);
  const experienceSection = findSection(sections, /experience|work history|employment|professional/i);
  const educationSection = findSection(sections, /education|academic|coursework/i);
  const projectsSection = findSection(sections, /projects|portfolio|selected work/i);

  const matchedInResume = keywordHits(workingText, matchedKeywords);
  const missingStillAbsent = missingKeywords.filter(
    (keyword) => !workingText.toLowerCase().includes(keyword.toLowerCase()),
  );
  const experienceBody = experienceSection?.body || '';
  const bulletCount = countBullets(experienceBody || workingText);
  const quantifiedCount = countQuantifiedLines(experienceBody || workingText);
  const impactRatio = bulletCount ? Math.round((quantifiedCount / bulletCount) * 100) : 0;

  const scanWhatDrivesIt = (() => {
    if (!hasSummary) {
      return scanSignal?.score && scanSignal.score >= 70
        ? 'The top of the resume still communicates some role context, but there is no clear summary paragraph to anchor a quick scan.'
        : 'No summary paragraph or headline block was detected near the top, so the role story is harder to catch in a quick scan.';
    }
    if (roleNamedEarly) {
      return `An ${summaryLabel} appears near the top and names the target role within the opening scan window.`;
    }
    if (scanSignal?.score && scanSignal.score >= 70) {
      return `An ${summaryLabel} appears near the top and gives enough role context for a quick scan, even without a labeled "Summary" heading.`;
    }
    return `An ${summaryLabel} is present, but the target role is not obvious in the first screen of text.`;
  })();

  const scanFocusNext = hasSummary
    ? roleNamedEarly
      ? `Tighten the ${summaryLabel} to lead with ${primaryRole || 'the target role'} and one outcome metric in the first sentence.`
      : `Revise the ${summaryLabel} so the first sentence names ${primaryRole || 'the target role'} and one measurable outcome.`
    : `Add a 2–3 line summary beneath ${structure.nameLine || 'your title'} that names ${primaryRole || 'the target role'} and one measurable outcome.`;

  const scoreSections: DeepDiveScoreSection[] = [
    {
      label: scanSignal?.label || '6-second scan',
      score: scanSignal?.score || 0,
      whatDrivesIt: scanWhatDrivesIt,
      focusNext: scanFocusNext,
    },
    {
      label: keywordSignal?.label || 'Keyword alignment',
      score: keywordSignal?.score || 0,
      whatDrivesIt:
        matchedInResume > 0
          ? `${matchedInResume} matched posting keyword${matchedInResume === 1 ? '' : 's'} appear in the resume${
              missingStillAbsent.length
                ? `, but ${missingStillAbsent.slice(0, 3).join(', ')} still ${missingStillAbsent.length === 1 ? 'is' : 'are'} absent.`
                : '.'
            }`
          : 'Few matched posting keywords appear verbatim in the current draft.',
      focusNext:
        missingStillAbsent.length > 0
          ? `Surface ${missingStillAbsent.slice(0, 3).join(', ')} in a dedicated skills block or in the top three experience bullets.`
          : 'Keep posting terms spelled exactly as they appear in the JD inside Skills and your strongest bullets.',
    },
    {
      label: impactSignal?.label || 'Impact evidence',
      score: impactSignal?.score || 0,
      whatDrivesIt:
        bulletCount > 0
          ? `${quantifiedCount} of ${bulletCount} bullet${bulletCount === 1 ? '' : 's'} include a measurable result (~${impactRatio}% impact density).`
          : 'Experience points read more like prose than scannable bullets, which makes impact harder to spot.',
      focusNext:
        impactRatio >= 50
          ? 'Keep the quantified bullets near the top of each role and tie each metric to a stakeholder or scope detail.'
          : 'Rewrite 2–3 task-led bullets to include tool + scope + one metric, starting with your most recent role.',
    },
  ];

  const resumeSections: DeepDiveResumeSection[] = [];

  resumeSections.push({
    title: 'Title & summary',
    present: hasSummary || Boolean(structure.nameLine),
    read: hasSummary
      ? structure.nameLine
        ? `${structure.nameLine} is at the top, followed by an ${summaryLabel}${summaryBody.length > 220 ? ' that runs long for a fast scan' : ' that reads clearly at a glance'}.`
        : `An ${summaryLabel} is present${summaryBody.length > 220 ? ' but runs long for a fast scan' : ' near the top of the resume'}.`
      : structure.nameLine
        ? `${structure.nameLine} appears at the top, but no summary paragraph was detected before the next section.`
        : 'No clear title or summary block was detected at the top of the resume.',
    suggestion: hasSummary
      ? `Tighten the ${summaryLabel} to two sentences: role target, scope, and one proof point.`
      : `Add a 2–3 line summary beneath ${structure.nameLine || 'your title'} that names ${primaryRole || 'the target role'} and one measurable outcome.`,
  });

  resumeSections.push({
    title: 'Skills & keywords',
    present: Boolean(skillsSection),
    read: skillsSection
      ? `${skillsSection.title} is separated from experience, which helps keyword recall. ${matchedInResume} matched posting terms appear in the draft.`
      : 'Skills and tools appear embedded in experience rather than in a dedicated keyword block.',
    suggestion:
      keywordsAdded.length > 0
        ? `Add or expand a Skills section with ${keywordsAdded.slice(0, 4).join(', ')} spelled exactly as in the posting.`
        : skillsSection
          ? 'Keep the flat skills list and mirror posting language for tools you genuinely use.'
          : 'Create a concise Skills section so ATS and quick scans can pick up posting terms reliably.',
  });

  resumeSections.push({
    title: 'Experience bullets',
    present: Boolean(experienceSection),
    read: experienceSection
      ? `${experienceSection.title} includes ${bulletCount || 'several'} bullet${bulletCount === 1 ? '' : 's'}${
          quantifiedCount ? `; ${quantifiedCount} show a measurable result.` : ', but few measurable results are visible.'
        }`
      : 'Experience is present, but the section is hard to parse into clear role blocks and bullets.',
    suggestion: experienceSection
      ? 'Reorder the top three bullets in your most recent role so posting-aligned, metric-backed wins appear first.'
      : 'Break work history into role headers with 3–5 bullets each, led by scope, tools, and outcomes.',
  });

  if (educationSection) {
    resumeSections.push({
      title: educationSection.title,
      present: true,
      read:
        educationSection.body.length > 180
          ? `${educationSection.title} is included with supporting detail beyond degree and institution.`
          : `${educationSection.title} is present and concise.`,
      suggestion: 'Keep this section compact unless coursework or honors directly support the target role.',
    });
  }

  if (projectsSection) {
    resumeSections.push({
      title: projectsSection.title,
      present: true,
      read: `${projectsSection.title} adds proof outside employment; ${countQuantifiedLines(projectsSection.body)} project line${countQuantifiedLines(projectsSection.body) === 1 ? '' : 's'} include a measurable result.`,
      suggestion:
        missingStillAbsent.length > 0
          ? `Use one project entry to demonstrate ${missingStillAbsent[0]} with a concrete outcome.`
          : 'Lead each project with the problem, your role, tools used, and one result.',
    });
  }

  const coveredTitles = new Set(
    [skillsSection, experienceSection, educationSection, projectsSection]
      .filter(Boolean)
      .map((section) => section!.title.toLowerCase()),
  );

  if (summary) {
    coveredTitles.add(summary.title.toLowerCase());
  }

  const otherSections = structure.sections.filter((section) => {
    if (coveredTitles.has(section.title.toLowerCase())) {
      return false;
    }
    if (structure.nameLine && section.title.toLowerCase() === structure.nameLine.toLowerCase()) {
      return false;
    }
    if (isLikelyPersonName(section.title)) {
      return false;
    }
    return true;
  });

  for (const section of otherSections.slice(0, 2)) {
    resumeSections.push({
      title: section.title,
      present: true,
      read: `${section.title} is included${section.body.length > 160 ? ' with enough detail to review' : ' as a short supporting block'}.`,
      suggestion: 'Keep only material that strengthens the target role narrative; trim generic filler.',
    });
  }

  if (!educationSection && !projectsSection && otherSections.length === 0 && structure.sections.length <= 1) {
    resumeSections.push({
      title: 'Supporting sections',
      present: false,
      read: 'No education, projects, or other supporting sections were detected beyond the core experience block.',
      suggestion:
        'Add only if relevant: a short Projects or Certifications section can carry posting keywords and proof the experience section misses.',
    });
  }

  return {
    intro: `Overall scan score is ${glance.overall}% (${glance.label.toLowerCase()}). The deeper read below explains what drove each score and how each major resume section contributed.`,
    scoreSections,
    resumeSections,
  };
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
  const structure = parseResumeStructure(workingText);
  const sections = extractResumeSections(workingText);
  const experienceSection = findSection(sections, /experience|work history|employment|professional/i);
  const hasOpeningSummary = Boolean(structure.summary?.body.trim());

  const keywordCoverage = input.matchedKeywords.length + keywordsAdded.length;
  const keywordScore = clampScore(42 + keywordCoverage * 6 + input.rewrites.length * 4);
  const impactScore = clampScore(
    35 + (workingText.match(/\d+%|\$\d|saved|improved|reduced|increased/gi) || []).length * 8,
  );
  const scanScore = clampScore(
    50 +
      (hasOpeningSummary ? 22 : 8) +
      (experienceSection ? 12 : 0) +
      (structure.nameLine ? 6 : 0),
  );
  const overall = clampScore((keywordScore + impactScore + scanScore) / 3);

  const glance: RecruiterGlanceScore = {
    overall,
    label: scoreLabel(overall),
    headline: `This reads as a ${input.fitLabel.toLowerCase()} fit for ${input.primaryRole || 'the target role'} in a quick first pass.`,
    signals: [
      {
        label: '6-second scan',
        score: scanScore,
        note: scanScore >= 70
          ? hasOpeningSummary
            ? 'Role story is visible above the fold.'
            : 'Some role context appears early, but a clearer summary would help the first scan.'
          : 'Role family and impact are buried below the fold.',
      },
      {
        label: 'Keyword alignment',
        score: keywordScore,
        note:
          keywordsAdded.length > 0
            ? `Still missing explicit mentions of ${keywordsAdded.slice(0, 3).join(', ')}.`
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

  const deepDive = buildDeepDive({
    glance,
    resumeText,
    workingText,
    structure,
    sections,
    matchedKeywords: input.matchedKeywords,
    missingKeywords: input.missingKeywords,
    keywordsAdded,
    primaryRole: input.primaryRole,
  });

  const skillsSection = findSection(sections, /skills|technical/i);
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
