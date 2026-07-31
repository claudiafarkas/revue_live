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

function findSection(sections: Array<{ title: string; body: string }>, pattern: RegExp) {
  return sections.find((section) => pattern.test(section.title));
}

function countBullets(text: string): number {
  return text
    .split('\n')
    .filter((line) => {
      const trimmed = line.trim();
      return trimmed.startsWith('-') || trimmed.startsWith('•') || trimmed.startsWith('*') || /^\d+[.)]\s/.test(trimmed);
    }).length;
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
  sections: Array<{ title: string; body: string }>;
  matchedKeywords: string[];
  missingKeywords: string[];
  keywordsAdded: string[];
  primaryRole: string | null;
}): RecruiterDeepDive {
  const { glance, resumeText, workingText, sections, matchedKeywords, missingKeywords, keywordsAdded, primaryRole } =
    input;
  const scanSignal = glance.signals.find((signal) => /6-second|scan/i.test(signal.label)) || glance.signals[0];
  const keywordSignal = glance.signals.find((signal) => /keyword/i.test(signal.label)) || glance.signals[1];
  const impactSignal = glance.signals.find((signal) => /impact/i.test(signal.label)) || glance.signals[2];

  const topChunk = workingText.slice(0, 650).toLowerCase();
  const roleNamedEarly = primaryRole ? topChunk.includes(primaryRole.toLowerCase()) : false;
  const summarySection = findSection(sections, /summary|profile|about|objective|headline/i);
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

  const scoreSections: DeepDiveScoreSection[] = [
    {
      label: scanSignal?.label || '6-second scan',
      score: scanSignal?.score || 0,
      whatDrivesIt: summarySection
        ? roleNamedEarly
          ? `Your ${summarySection.title.toLowerCase()} section appears early and names the target role in the opening scan window.`
          : `A ${summarySection.title.toLowerCase()} section is present, but the target role is not obvious in the first screen of text.`
        : 'No dedicated summary or headline block was detected, so the role story may not register in a quick scan.',
      focusNext: summarySection
        ? `Lead the ${summarySection.title.toLowerCase()} with ${primaryRole || 'the target role'} and one outcome metric in the first sentence.`
        : `Add a short summary under the title that names ${primaryRole || 'the target role'} and the business outcome you own.`,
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

  const openingLines = resumeText.split('\n').map((line) => line.trim()).filter(Boolean).slice(0, 4);
  const hasNameLine = openingLines.some((line) => line.length <= 48 && !/[@|http|linkedin|github]/i.test(line));
  const summaryBody = summarySection?.body || (sections[0]?.title === 'Profile' ? sections[0].body : '');

  resumeSections.push({
    title: 'Title & summary',
    present: Boolean(summarySection || summaryBody),
    read: summarySection
      ? `${summarySection.title} is present${summaryBody.length > 220 ? ' but runs long for a fast scan' : ' and readable at a glance'}.`
      : hasNameLine
        ? 'A name or title line appears at the top, but no summary or headline block was detected.'
        : 'No clear title or summary block was detected at the top of the resume.',
    suggestion: summarySection
      ? `Tighten the ${summarySection.title.toLowerCase()} to two sentences: role target, scope, and one proof point.`
      : `Add a 2–3 line summary beneath your title that names ${primaryRole || 'the target role'} and one measurable outcome.`,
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
    [summarySection, skillsSection, experienceSection, educationSection, projectsSection]
      .filter(Boolean)
      .map((section) => section!.title.toLowerCase()),
  );
  const otherSections = sections.filter((section) => !coveredTitles.has(section.title.toLowerCase()));

  for (const section of otherSections.slice(0, 2)) {
    if (section.title === 'Profile' && summarySection) {
      continue;
    }
    resumeSections.push({
      title: section.title,
      present: true,
      read: `${section.title} is included${section.body.length > 160 ? ' with enough detail to review' : ' as a short supporting block'}.`,
      suggestion: 'Keep only material that strengthens the target role narrative; trim generic filler.',
    });
  }

  if (!educationSection && !projectsSection && otherSections.length === 0 && sections.length <= 2) {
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
  const sections = extractResumeSections(workingText);
  const experienceSection = sections.find((section) => /experience|work history/i.test(section.title));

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
    headline: `This reads as a ${input.fitLabel.toLowerCase()} fit for ${input.primaryRole || 'the target role'} in a quick first pass.`,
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
