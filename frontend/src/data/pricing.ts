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
  description: string;
};

export type ComparisonRow = {
  feature: string;
  trial: string;
  basic: string;
  mid: string;
  premium: string;
};

export const pricingPlans: PricingPlan[] = [
  {
    name: 'Basic',
    price: '$2',
    cadence: '/report',
    badge: 'Take it with you',
    cardClass: 'account-plan-card account-plan-card--basic',
    features: [
      'Full Revue Report (same as trial)',
      'Formatted PDF download',
      '30-day report storage',
      'Up to 5 job postings',
      'Shareable report link',
    ],
    note: 'Best when you want to keep and share your report.',
  },
  {
    name: 'Mid',
    price: '$3',
    cadence: '/report',
    badge: 'Most Popular',
    cardClass: 'account-plan-card account-plan-card--pro',
    features: [
      'Everything in Basic',
      'Target role snapshot',
      '1 quick-win rewrite tip',
      'Up to 8 job postings',
      'Teasers for Premium features',
    ],
    note: 'Best when you are applying to a specific role.',
  },
  {
    name: 'Premium',
    price: '$5',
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
    name: 'Starter Pack',
    credits: '5 credits',
    price: '$9',
    description: 'Mix of reports for a light search week.',
  },
  {
    name: 'Job Search Bundle',
    credits: '10 credits',
    price: '$15',
    description: 'Eight credits plus two bonus — enough for a full search cycle.',
  },
  {
    name: 'Premium Focus',
    credits: '15 credits',
    price: '$20',
    description: 'Five premium-depth reports at a lower per-report cost.',
  },
  {
    name: 'Career Sprint',
    credits: '10 credits',
    price: '$14',
    description: 'Balanced basic, mid, and premium mix for two active weeks.',
  },
];

export const pricingComparisonRows: ComparisonRow[] = [
  {
    feature: 'Price',
    trial: '3 free reports',
    basic: '$2 / report',
    mid: '$3 / report',
    premium: '$5 / report',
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
    trial: 'Teaser',
    basic: 'Teaser',
    mid: 'Yes',
    premium: 'Yes',
  },
  {
    feature: 'Rewrite workspace',
    trial: 'Teaser',
    basic: 'Teaser',
    mid: '1 tip',
    premium: 'Full',
  },
  {
    feature: 'Interview prep',
    trial: 'Teaser',
    basic: 'Teaser',
    mid: 'Teaser',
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
