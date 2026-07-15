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
  basic: '$1.99',
  mid: '$3.99',
  premium: '$6.99',
} as const;

export const pricingPlans: PricingPlan[] = [
  {
    name: 'Basic',
    price: TIER_PRICES.basic,
    cadence: '/report',
    badge: 'Take it with you',
    cardClass: 'account-plan-card account-plan-card--basic',
    features: [
      'Full Revue Report (same as trial)',
      'Formatted PDF download',
      '30-day report storage',
      'Up to 5 job postings',
      'Shareable report link',
      'Preview of Mid features (rewrite tip)',
    ],
    note: 'Best when you want to keep and share your report.',
  },
  {
    name: 'Mid',
    price: TIER_PRICES.mid,
    cadence: '/report',
    badge: 'Most Popular',
    cardClass: 'account-plan-card account-plan-card--pro',
    features: [
      'Everything in Basic',
      '1 quick-win rewrite tip',
      'Up to 8 job postings',
      'Preview of Premium features (target role deep-dive, interview prep, full rewrite)',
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
    credits: '10 Basic credits',
    price: '$16.99',
    savings: '~15% off solo rate',
    badge: 'Active search',
    cardClass: 'account-plan-card account-plan-card--bundle account-plan-card--bundle-search',
    description: 'Ten Basic-tier credits for an active search week.',
  },
  {
    name: 'Full Search Bundle',
    credits: '20 Basic credits',
    price: '$29.99',
    savings: '~25% off solo rate',
    badge: 'Best value',
    cardClass: 'account-plan-card account-plan-card--bundle account-plan-card--bundle-full',
    description: 'Twenty Basic-tier credits for a full search cycle.',
  },
];

export const pricingComparisonRows: ComparisonRow[] = [
  {
    feature: 'Price',
    trial: '3 free reports',
    basic: `${TIER_PRICES.basic} / report`,
    mid: `${TIER_PRICES.mid} / report`,
    premium: `${TIER_PRICES.premium} / report`,
  },
  {
    feature: 'Job postings max',
    trial: '3',
    basic: '5',
    mid: '8',
    premium: '10',
  },
  {
    feature: 'Full Revue Report',
    trial: 'Yes',
    basic: 'Yes',
    mid: 'Yes',
    premium: 'Yes',
  },
  {
    feature: 'Shareable link',
    trial: 'Yes',
    basic: 'Yes',
    mid: 'Yes',
    premium: 'Yes',
  },
  {
    feature: 'PDF download',
    trial: 'No',
    basic: 'Yes',
    mid: 'Yes',
    premium: 'Yes',
  },
  {
    feature: 'Report storage',
    trial: 'While active',
    basic: '30 days',
    mid: '30 days',
    premium: 'Permanent',
  },
  {
    feature: 'Target role snapshot',
    trial: '—',
    basic: '—',
    mid: 'Premium preview',
    premium: 'Yes',
  },
  {
    feature: 'Rewrite workspace',
    trial: '—',
    basic: 'Mid preview',
    mid: '1 tip',
    premium: 'Full',
  },
  {
    feature: 'Interview prep',
    trial: '—',
    basic: '—',
    mid: 'Premium preview',
    premium: 'Full',
  },
  {
    feature: 'Target role deep-dive',
    trial: '—',
    basic: '—',
    mid: '—',
    premium: 'Full',
  },
  {
    feature: 'Version compare',
    trial: 'No',
    basic: 'Score delta',
    mid: 'Score delta',
    premium: 'Full narrative',
  },
];

export const SEQUENTIAL_UPGRADE_NOTE =
  'Each tier previews the next step only — Basic shows Mid features, Mid shows Premium features — so the upgrade path stays clear.';
