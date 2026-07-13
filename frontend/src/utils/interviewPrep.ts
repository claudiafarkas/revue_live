import { inferTargetPostingIndex } from './postingSimilarity';

export type InterviewFieldTrack =
  | 'stem_technical'
  | 'stem_analytical'
  | 'business_operations'
  | 'creative_communications'
  | 'general';

export type ChosenJdFocus = {
  index: number;
  preview: string;
  roleTitle: string | null;
  explicitlyChosen: boolean;
  postingLabel: string;
};

export type InterviewPrepPaths = {
  primaryLabel: string;
  primaryQuestions: string[];
  secondaryLabel: string;
  secondaryQuestions: string[];
};

export type ExpandedInterviewPrep = {
  fieldTrack: InterviewFieldTrack;
  fieldTrackLabel: string;
  chosenJd: ChosenJdFocus;
  paths: InterviewPrepPaths;
  personalized: {
    strengths: string[];
    gapQuestions: string[];
    jdSpecificQuestions: string[];
    talkingPoints: string[];
  };
};

const STEM_TECHNICAL_SIGNALS = [
  'software',
  'engineer',
  'developer',
  'backend',
  'frontend',
  'full stack',
  'devops',
  'kubernetes',
  'docker',
  'api',
  'infrastructure',
  'machine learning',
  'mlops',
  'platform',
];

const STEM_ANALYTICAL_SIGNALS = [
  'data analyst',
  'data scientist',
  'analytics',
  'sql',
  'tableau',
  'looker',
  'statistics',
  'research',
  'bi ',
  'business intelligence',
  'warehouse',
  'etl',
];

const BUSINESS_SIGNALS = [
  'project manager',
  'program manager',
  'operations',
  'consultant',
  'strategy',
  'product manager',
  'account manager',
  'customer success',
  'business analyst',
];

const CREATIVE_SIGNALS = [
  'marketing',
  'designer',
  'content',
  'communications',
  'writer',
  'copywriter',
  'brand',
  'creative',
  'ux',
  'ui ',
];

function normalizeText(value: string): string {
  return value.toLowerCase().replace(/\s+/g, ' ');
}

function countSignals(text: string, signals: string[]): number {
  const normalized = normalizeText(text);
  return signals.reduce((count, signal) => (normalized.includes(signal) ? count + 1 : count), 0);
}

export function classifyInterviewField(input: {
  postingText: string;
  primaryRole?: string | null;
  resumeKeywords?: string[];
}): InterviewFieldTrack {
  const corpus = [input.postingText, input.primaryRole || '', ...(input.resumeKeywords || [])].join(' ');
  const scores = {
    stem_technical: countSignals(corpus, STEM_TECHNICAL_SIGNALS),
    stem_analytical: countSignals(corpus, STEM_ANALYTICAL_SIGNALS),
    business_operations: countSignals(corpus, BUSINESS_SIGNALS),
    creative_communications: countSignals(corpus, CREATIVE_SIGNALS),
  };

  const best = Object.entries(scores).sort((left, right) => right[1] - left[1])[0];
  if (!best || best[1] === 0) {
    return 'general';
  }

  return best[0] as InterviewFieldTrack;
}

const FIELD_TRACK_LABELS: Record<InterviewFieldTrack, string> = {
  stem_technical: 'STEM · Technical',
  stem_analytical: 'STEM · Analytical',
  business_operations: 'Business & Operations',
  creative_communications: 'Creative & Communications',
  general: 'General Professional',
};

function extractRoleTitle(postingText: string): string | null {
  const lines = postingText
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean);

  for (const line of lines.slice(0, 6)) {
    if (line.length > 8 && line.length <= 90 && !line.endsWith('.') && !/^[•\-*]/.test(line)) {
      if (/\b(engineer|analyst|manager|scientist|designer|developer|lead|director|specialist|coordinator)\b/i.test(line)) {
        return line.replace(/\s+/g, ' ');
      }
    }
  }

  return null;
}

export function buildJdPreview(postingText: string, maxLines = 4): string {
  const lines = postingText
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .slice(0, maxLines);

  if (!lines.length) {
    return 'No posting preview available.';
  }

  return lines.join('\n');
}

function extractJdRequirementPhrases(postingText: string): string[] {
  const lines = postingText
    .split('\n')
    .map((line) => line.replace(/^[\s•\-*]+/, '').trim())
    .filter((line) => line.length >= 12 && line.length <= 180);

  const requirementLines = lines.filter((line) =>
    /\b(required|must|need|experience with|proficient|responsible for|you will|qualifications|skills)\b/i.test(line),
  );

  const source = requirementLines.length ? requirementLines : lines.slice(0, 8);
  return source.slice(0, 6);
}

function buildPathQuestions(
  fieldTrack: InterviewFieldTrack,
  roleLabel: string,
  postingText: string,
  missingKeywords: string[],
): InterviewPrepPaths {
  const jdPhrases = extractJdRequirementPhrases(postingText);

  if (fieldTrack === 'stem_technical') {
    return {
      primaryLabel: 'Technical & system depth',
      primaryQuestions: [
        `Walk me through the most complex system or pipeline you built that relates to ${roleLabel}.`,
        'How do you approach debugging when production behavior diverges from expected output?',
        jdPhrases[0]
          ? `This role mentions: "${jdPhrases[0]}". Tell me about a project where you applied that directly.`
          : 'Describe a design tradeoff you made between speed, reliability, and maintainability.',
        missingKeywords[0]
          ? `How have you used ${missingKeywords[0]} in a production or stakeholder-facing context?`
          : 'What technical decision are you most proud of from your last role?',
      ],
      secondaryLabel: 'Behavioral & collaboration',
      secondaryQuestions: [
        'Tell me about a time you translated a technical constraint for a non-technical stakeholder.',
        'Describe a situation where you had to push back on scope while protecting delivery quality.',
        'How do you prioritize technical debt against feature requests?',
      ],
    };
  }

  if (fieldTrack === 'stem_analytical') {
    return {
      primaryLabel: 'Analytical & technical depth',
      primaryQuestions: [
        `Describe an analysis you led that influenced a decision for ${roleLabel}.`,
        'How do you validate data quality before presenting insights to leadership?',
        jdPhrases[0]
          ? `The posting calls out "${jdPhrases[0]}". Share a project where that was central to your work.`
          : 'Walk me through a metric you defined and how you measured impact.',
        missingKeywords[0]
          ? `Give an example of using ${missingKeywords[0]} to answer a business question end to end.`
          : 'How do you communicate uncertainty in your analysis?',
      ],
      secondaryLabel: 'Stakeholder & storytelling',
      secondaryQuestions: [
        'Tell me about a time a stakeholder disagreed with your findings. What did you do?',
        'How do you tailor the same analysis for executives versus operators?',
        'Describe a deadline where you had to deliver useful insight with incomplete data.',
      ],
    };
  }

  if (fieldTrack === 'business_operations') {
    return {
      primaryLabel: 'Execution & operations',
      primaryQuestions: [
        `How have you driven outcomes in a role similar to ${roleLabel}?`,
        'Tell me about a cross-functional initiative you owned from intake to delivery.',
        jdPhrases[0]
          ? `This role highlights "${jdPhrases[0]}". Describe how you have done that in practice.`
          : 'How do you keep multiple workstreams aligned when priorities shift?',
      ],
      secondaryLabel: 'Leadership & judgment',
      secondaryQuestions: [
        'Describe a time you made a decision with incomplete information.',
        'Tell me about a conflict between teams and how you resolved it.',
        'How do you measure whether a process change actually improved outcomes?',
      ],
    };
  }

  if (fieldTrack === 'creative_communications') {
    return {
      primaryLabel: 'Creative process & craft',
      primaryQuestions: [
        `Walk me through a project that best represents your fit for ${roleLabel}.`,
        'How do you gather requirements when the brief is ambiguous?',
        jdPhrases[0]
          ? `The posting references "${jdPhrases[0]}". Show me how that shows up in your work.`
          : 'How do you iterate when feedback conflicts with your creative direction?',
      ],
      secondaryLabel: 'Communication & influence',
      secondaryQuestions: [
        'Tell me about a campaign or deliverable that changed stakeholder behavior.',
        'How do you defend creative choices with business impact language?',
        'Describe a time you simplified a complex message for a specific audience.',
      ],
    };
  }

  return {
    primaryLabel: 'Role-specific depth',
    primaryQuestions: [
      `Why are you a strong fit for ${roleLabel} based on your recent work?`,
      jdPhrases[0]
        ? `The posting mentions "${jdPhrases[0]}". Tell me about relevant experience.`
        : 'What accomplishment best maps to this role scope?',
      missingKeywords[0]
        ? `Where have you demonstrated ${missingKeywords[0]} with measurable impact?`
        : 'What would you need to ramp fastest in the first 30 days?',
    ],
    secondaryLabel: 'Behavioral & situational',
    secondaryQuestions: [
      'Tell me about a time you had to learn something new quickly for a deadline.',
      'Describe a situation where your work changed a team decision.',
      'How do you handle competing priorities from multiple stakeholders?',
    ],
  };
}

function buildJdSpecificQuestions(postingText: string, roleLabel: string): string[] {
  const phrases = extractJdRequirementPhrases(postingText);
  return phrases.map((phrase) => {
    const shortened = phrase.length > 110 ? `${phrase.slice(0, 107)}...` : phrase;
    return `This role expects "${shortened}". What example from your resume best proves you can do that for ${roleLabel}?`;
  });
}

function resolveChosenPosting(input: {
  postings: string[];
  targetPostingIndex?: number | null;
}): { index: number; text: string; explicitlyChosen: boolean } {
  const filledIndices = input.postings
    .map((posting, index) => ({ posting: posting.trim(), index }))
    .filter((entry) => entry.posting.length > 0);

  if (!filledIndices.length) {
    return { index: 0, text: '', explicitlyChosen: false };
  }

  if (
    typeof input.targetPostingIndex === 'number' &&
    input.targetPostingIndex >= 0 &&
    input.targetPostingIndex < input.postings.length &&
    input.postings[input.targetPostingIndex]?.trim()
  ) {
    return {
      index: input.targetPostingIndex,
      text: input.postings[input.targetPostingIndex].trim(),
      explicitlyChosen: true,
    };
  }

  const inferredIndex = inferTargetPostingIndex(input.postings);
  return {
    index: inferredIndex,
    text: input.postings[inferredIndex]?.trim() || filledIndices[0].posting,
    explicitlyChosen: false,
  };
}

export function buildExpandedInterviewPrep(input: {
  strengths?: string[];
  missingKeywords?: string[];
  matchedKeywords?: string[];
  resumeKeywords?: string[];
  primaryRole?: string | null;
  recommendations?: string[];
  postings?: string[];
  targetPostingIndex?: number | null;
}): ExpandedInterviewPrep {
  const postings = input.postings || [];
  const chosen = resolveChosenPosting({
    postings,
    targetPostingIndex: input.targetPostingIndex,
  });
  const roleTitle = extractRoleTitle(chosen.text);
  const roleLabel = roleTitle || input.primaryRole || 'this role';
  const fieldTrack = classifyInterviewField({
    postingText: chosen.text,
    primaryRole: input.primaryRole,
    resumeKeywords: input.resumeKeywords || input.matchedKeywords,
  });

  const strengths = (input.strengths || []).filter(Boolean).slice(0, 5);
  const gaps = (input.missingKeywords || []).filter(Boolean).slice(0, 5);
  const paths = buildPathQuestions(fieldTrack, roleLabel, chosen.text, gaps);

  const gapQuestions = gaps.map(
    (gap) => `You may be asked how you have used ${gap} in practice for ${roleLabel}. Prepare a scoped example with outcome.`,
  );

  const personalizedStrengths =
    strengths.length > 0
      ? strengths.map((strength) => `Lead with: ${strength}`)
      : (input.matchedKeywords || []).slice(0, 4).map((keyword) => `Anchor answers around your ${keyword} experience.`);

  if (!personalizedStrengths.length) {
    personalizedStrengths.push(
      'Open with the strongest overlap between your resume and the chosen posting requirements.',
    );
  }

  const jdSpecificQuestions = buildJdSpecificQuestions(chosen.text, roleLabel);
  const talkingPoints = (input.recommendations || []).slice(0, 4);

  if (!gapQuestions.length) {
    gapQuestions.push(
      `Prepare one story that shows end-to-end ownership relevant to ${roleLabel}.`,
      'Anticipate a question about your biggest gap relative to this posting and how you are closing it.',
    );
  }

  return {
    fieldTrack,
    fieldTrackLabel: FIELD_TRACK_LABELS[fieldTrack],
    chosenJd: {
      index: chosen.index,
      preview: buildJdPreview(chosen.text),
      roleTitle,
      explicitlyChosen: chosen.explicitlyChosen,
      postingLabel: `Job Posting ${chosen.index + 1}`,
    },
    paths,
    personalized: {
      strengths: personalizedStrengths,
      gapQuestions,
      jdSpecificQuestions,
      talkingPoints,
    },
  };
}
