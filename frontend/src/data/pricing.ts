export type PricingPlan = {
  name: string;
  price: string;
  cadence: string;
  badge: string;
  cardClass: string;
  features: string[];
  note: string;
};

export type CreditBundle = {
  name: string;
  credits: string;
  price: string;
  savings: string;
  description: string;
  badge: string;
  cardClass: string;
};

export type ComparisonRow = {
  feature: string;
  trial: string;
  basic: string;
  mid: string;
  premium: string;
};

export const TIER_PRICES = {
  basic: '$2.99',
  mid: '$7.99',
  premium: '$9.99',
} as const;

export const POSTING_MAX_BY_TIER = {
  trial: 3,
  basic: 3,
  mid: 5,
  premium: 10,
} as const;

const CHECK = '✓';
const DASH = '—';

export const pricingPlans: PricingPlan[] = [
  {
    name: 'Basic',
    price: TIER_PRICES.basic,
    cadence: '/report',
    badge: 'Take it with you',
    cardClass: 'account-plan-card account-plan-card--basic',
    features: [
      'Full Revue Report (same as trial)',
      '30-day report storage',
      'Up to 3 job postings',
      'Shareable report link',
      'Preview of Mid features (rewrite tip)',
    ],
    note: 'Best when you want a structured read without extra prep tools.',
  },
  {
    name: 'Mid',
    price: TIER_PRICES.mid,
    cadence: '/report',
    badge: 'Most Popular',
    cardClass: 'account-plan-card account-plan-card--pro',
    features: [
      'Everything in Basic',
      'Formatted PDF download',
      '1 quick-win rewrite tip',
      'Up to 5 job postings',
      'Preview of Premium features (interview prep, full rewrite)',
    ],
    note: 'Best when you are applying to a specific role.',
  },
  {
    name: 'Premium',
    price: TIER_PRICES.premium,
    cadence: '/report',
    badge: 'Land the role',
    cardClass: 'account-plan-card account-plan-card--team',
    features: [
      'Everything in Mid',
      'Target role deep-dive',
      'Full rewrite workspace',
      'Interview prep',
      'Permanent storage · up to 10 postings',
    ],
    note: 'Best when you want full prep for one application.',
  },
];

export const creditBundles: CreditBundle[] = [
  {
    name: 'Job Search Bundle',
    credits: '3 Premium reports',
    price: '$25.99',
    savings: '~13% off solo rate',
    badge: 'Active search',
    cardClass: 'account-plan-card account-plan-card--bundle account-plan-card--bundle-search',
    description: 'Three Premium reports (9 credits) for an active search week.',
  },
  {
    name: 'Full Search Bundle',
    credits: '5 Premium reports',
    price: '$37.99',
    savings: '~24% off solo rate',
    badge: 'Best value',
    cardClass: 'account-plan-card account-plan-card--bundle account-plan-card--bundle-full',
    description: 'Five Premium reports (15 credits) for a full search cycle.',
  },
];

export const pricingComparisonRows: ComparisonRow[] = [
  {
    feature: 'Price per report',
    trial: '1 free report',
    basic: TIER_PRICES.basic,
    mid: TIER_PRICES.mid,
    premium: TIER_PRICES.premium,
  },
  {
    feature: 'Job postings included',
    trial: '3',
    basic: '3',
    mid: '5',
    premium: '10',
  },
  {
    feature: 'Report storage',
    trial: 'Session',
    basic: '30 days',
    mid: '30 days',
    premium: 'Permanent',
  },
  {
    feature: 'Full fit report',
    trial: CHECK,
    basic: CHECK,
    mid: CHECK,
    premium: CHECK,
  },
  {
    feature: 'Shareable report link',
    trial: CHECK,
    basic: CHECK,
    mid: CHECK,
    premium: CHECK,
  },
  {
    feature: 'PDF download',
    trial: DASH,
    basic: DASH,
    mid: CHECK,
    premium: CHECK,
  },
  {
    feature: 'Resume rewrite tips',
    trial: DASH,
    basic: DASH,
    mid: CHECK,
    premium: CHECK,
  },
  {
    feature: 'Interview prep',
    trial: DASH,
    basic: DASH,
    mid: DASH,
    premium: CHECK,
  },
  {
    feature: 'Target role analysis',
    trial: DASH,
    basic: DASH,
    mid: CHECK,
    premium: CHECK,
  },
];

export const SEQUENTIAL_UPGRADE_NOTE =
  'Each tier previews the next step only — Basic shows Mid features, Mid shows Premium features — so the upgrade path stays clear.';
