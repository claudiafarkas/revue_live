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

export type ToolPrepItem = {
  tool: string;
  status: 'ready' | 'brush_up' | 'learn';
  statusLabel: string;
  practiceIdeas: string[];
};

export type ExpandedInterviewPrep = {
  fieldTrack: InterviewFieldTrack;
  fieldTrackLabel: string;
  chosenJd: ChosenJdFocus;
  paths: InterviewPrepPaths;
  toolPrep: ToolPrepItem[];
  questionsToAsk: {
    jdSpecific: string[];
    general: string[];
  };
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

function formatToolLabel(tool: string): string {
  const labels: Record<string, string> = {
    sql: 'SQL',
    python: 'Python',
    r: 'R',
    javascript: 'JavaScript',
    typescript: 'TypeScript',
    'power bi': 'Power BI',
    'machine learning': 'Machine Learning',
    'scikit-learn': 'scikit-learn',
    node: 'Node.js',
    'node.js': 'Node.js',
    aws: 'AWS',
    gcp: 'GCP',
    azure: 'Azure',
    dbt: 'dbt',
    etl: 'ETL',
    api: 'APIs',
    'ci/cd': 'CI/CD',
    github: 'GitHub',
    gitlab: 'GitLab',
    jira: 'Jira',
    figma: 'Figma',
    excel: 'Excel',
  };

  const key = tool.toLowerCase();
  if (labels[key]) {
    return labels[key];
  }

  return tool
    .split(/[\s_-]+/)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ');
}

const KNOWN_TOOLS = [
  'python',
  'sql',
  'r',
  'tableau',
  'looker',
  'power bi',
  'excel',
  'spark',
  'pyspark',
  'aws',
  'gcp',
  'azure',
  'docker',
  'kubernetes',
  'dbt',
  'snowflake',
  'bigquery',
  'redshift',
  'postgres',
  'postgresql',
  'mysql',
  'pandas',
  'numpy',
  'scikit-learn',
  'tensorflow',
  'pytorch',
  'javascript',
  'typescript',
  'react',
  'node.js',
  'node',
  'java',
  'scala',
  'airflow',
  'kafka',
  'git',
  'github',
  'gitlab',
  'jira',
  'salesforce',
  'hubspot',
  'figma',
  'machine learning',
  'statistics',
  'a/b testing',
  'ab testing',
  'excel',
  'powerpoint',
  'slack',
  'notion',
  'terraform',
  'linux',
  'bash',
  'shell',
  'api',
  'rest',
  'graphql',
  'etl',
  'mlops',
  'ci/cd',
  'hadoop',
  'hive',
  'matlab',
  'sas',
  'stata',
  'spark sql',
  'looker studio',
  'quicksight',
];

const TOOL_PRACTICE_IDEAS: Record<string, string[]> = {
  sql: [
    'Run 5–10 medium LeetCode SQL problems focused on joins, window functions, and aggregations.',
    'Walk through a case-style prompt: define a metric, write the query, and explain tradeoffs aloud.',
  ],
  python: [
    'Solve 2–3 data manipulation problems with pandas (groupby, merge, missing data).',
    'Rebuild a small analysis script tied to this role’s domain and narrate your decisions out loud.',
  ],
  tableau: [
    'Rebuild one dashboard from scratch using a public dataset related to the posting’s industry.',
    'Practice explaining one chart choice in business terms, not just tool mechanics.',
  ],
  looker: [
    'Review LookML basics and practice describing how you would model a core business metric.',
    'Sketch an explore flow that answers one question from the JD in a stakeholder demo.',
  ],
  'power bi': [
    'Build a one-page report with DAX measures that mirror a KPI mentioned in the posting.',
    'Practice walking through refresh logic, data model relationships, and one insight callout.',
  ],
  dbt: [
    'Create a tiny dbt project with staging + mart models and explain testing/lineage choices.',
    'Practice describing how you would refactor an existing SQL workflow into dbt models.',
  ],
  snowflake: [
    'Review warehouse sizing, role grants, and one query optimization example you can explain.',
    'Practice a whiteboard answer on moving an existing pipeline into Snowflake.',
  ],
  aws: [
    'Map one JD requirement to a concrete AWS service and rehearse a project story using it.',
    'Review the architecture for a pipeline you would propose in the first 30 days.',
  ],
  docker: [
    'Containerize a small script and explain the Dockerfile choices in an interview setting.',
    'Practice describing how containers fit into a deployment workflow for this role.',
  ],
  kubernetes: [
    'Review pod/service basics and prepare one example of how you operated or debugged a cluster.',
    'Practice explaining rollout, monitoring, and failure recovery in plain language.',
  ],
  excel: [
    'Refresh advanced formulas, pivot tables, and one scenario model tied to business decisions.',
    'Prepare a short example where Excel supported analysis before moving to a production stack.',
  ],
  statistics: [
    'Review hypothesis testing, confidence intervals, and one experiment-design example.',
    'Practice explaining a past A/B test or quasi-experiment with assumptions and limitations.',
  ],
  'a/b testing': [
    'Write out a sample experiment plan: hypothesis, metric, sample size, and decision rule.',
    'Prepare a story where test results changed a product or business decision.',
  ],
  'machine learning': [
    'Review one end-to-end ML project: problem framing, features, evaluation, and deployment limits.',
    'Practice explaining bias/variance, validation strategy, and stakeholder communication.',
  ],
};

function defaultPracticeIdeas(tool: string, roleLabel: string): string[] {
  const label = formatToolLabel(tool);
  return [
    `Search "${label} interview questions" and rehearse 3 answers tied to ${roleLabel}.`,
    `Find one hands-on tutorial or case study using ${label} and complete it before the interview.`,
  ];
}

function getPracticeIdeas(tool: string, roleLabel: string): string[] {
  const key = tool.toLowerCase();
  return TOOL_PRACTICE_IDEAS[key] || defaultPracticeIdeas(tool, roleLabel);
}

function extractToolsFromPosting(postingText: string): string[] {
  const normalized = postingText.toLowerCase();
  const found = new Map<string, string>();

  for (const tool of KNOWN_TOOLS) {
    const pattern = new RegExp(`\\b${tool.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`, 'i');
    if (pattern.test(normalized)) {
      found.set(tool.toLowerCase(), tool);
    }
  }

  const inlinePatterns = [
    /experience with ([a-z0-9+#./\- ]{2,40})/gi,
    /proficien(?:t|cy) (?:in|with) ([a-z0-9+#./\- ]{2,40})/gi,
    /knowledge of ([a-z0-9+#./\- ]{2,40})/gi,
    /using ([A-Z][A-Za-z0-9+#./\- ]{1,30})/g,
    /(?:familiar|comfortable) with ([a-z0-9+#./\- ]{2,40})/gi,
  ];

  for (const pattern of inlinePatterns) {
    for (const match of postingText.matchAll(pattern)) {
      const raw = match[1]?.split(/[,;|•]/)[0]?.trim().toLowerCase();
      if (!raw || raw.length < 2 || raw.length > 32) {
        continue;
      }
      const known = KNOWN_TOOLS.find((tool) => raw.includes(tool) || tool.includes(raw));
      if (known) {
        found.set(known.toLowerCase(), known);
      }
    }
  }

  return [...found.values()].slice(0, 8);
}

function buildToolPrep(input: {
  postingText: string;
  roleLabel: string;
  matchedKeywords: string[];
  missingKeywords: string[];
  resumeKeywords: string[];
}): ToolPrepItem[] {
  const tools = extractToolsFromPosting(input.postingText);
  if (!tools.length) {
    const fallbackTools = [...input.missingKeywords, ...input.matchedKeywords]
      .filter(Boolean)
      .slice(0, 5)
      .map((keyword) => keyword.toLowerCase());

    for (const keyword of fallbackTools) {
      if (!tools.includes(keyword)) {
        tools.push(keyword);
      }
    }
  }

  const resumeCorpus = [...input.resumeKeywords, ...input.matchedKeywords].map((value) => value.toLowerCase());

  return tools.map((tool) => {
    const normalized = tool.toLowerCase();
    const inResume = resumeCorpus.some(
      (keyword) => keyword.includes(normalized) || normalized.includes(keyword),
    );
    const isGap = input.missingKeywords.some(
      (keyword) => keyword.toLowerCase().includes(normalized) || normalized.includes(keyword.toLowerCase()),
    );

    let status: ToolPrepItem['status'] = 'ready';
    let statusLabel = 'Already on your resume';

    if (!inResume) {
      status = 'learn';
      statusLabel = 'New for this role';
    } else if (isGap) {
      status = 'brush_up';
      statusLabel = 'Brush up before interviewing';
    }

    return {
      tool: formatToolLabel(tool),
      status,
      statusLabel,
      practiceIdeas: getPracticeIdeas(tool, input.roleLabel),
    };
  });
}

function buildQuestionsToAsk(input: {
  postingText: string;
  roleLabel: string;
  fieldTrack: InterviewFieldTrack;
}): { jdSpecific: string[]; general: string[] } {
  const phrases = extractJdRequirementPhrases(input.postingText).slice(0, 3);
  const jdSpecific = [
    ...phrases.map(
      (phrase) =>
        `You mention "${phrase.length > 90 ? `${phrase.slice(0, 87)}...` : phrase}"—what does success look like in the first 90 days?`,
    ),
    `What are the highest-priority problems this ${input.roleLabel} hire should solve first?`,
    'How is the team structured, and who would I partner with most closely week to week?',
    'What tools and workflows does the team already use, and where are the biggest process gaps today?',
  ].slice(0, 5);

  const general = [
    'What does a strong first 30 days look like in this role?',
    'How do you measure performance for this team beyond output volume?',
    'What is the biggest challenge the team is facing right now?',
    'How does this role contribute to broader company goals this quarter?',
    'What do high performers on this team do differently?',
  ];

  if (input.fieldTrack === 'stem_analytical' || input.fieldTrack === 'stem_technical') {
    jdSpecific.push('What data sources, stack constraints, or legacy systems should I expect to work with?');
    general.push('How are technical decisions balanced against speed and stakeholder deadlines?');
  }

  return {
    jdSpecific: [...new Set(jdSpecific)].slice(0, 5),
    general: general.slice(0, 5),
  };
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

  const toolPrep = buildToolPrep({
    postingText: chosen.text,
    roleLabel,
    matchedKeywords: input.matchedKeywords || [],
    missingKeywords: gaps,
    resumeKeywords: input.resumeKeywords || [],
  });

  const questionsToAsk = buildQuestionsToAsk({
    postingText: chosen.text,
    roleLabel,
    fieldTrack,
  });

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
    toolPrep,
    questionsToAsk,
    personalized: {
      strengths: personalizedStrengths,
      gapQuestions,
      jdSpecificQuestions,
      talkingPoints,
    },
  };
}
