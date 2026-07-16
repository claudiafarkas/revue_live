import type { PaidReportTier, ReportTier } from '../types/credits';
import { TIER_CREDIT_COST } from '../types/credits';

export type UpgradePath = {
  targetTier: PaidReportTier;
  creditCost: number;
  label: string;
};

const TIER_LABELS: Record<PaidReportTier, string> = {
  basic: 'Basic',
  mid: 'Mid',
  premium: 'Premium',
};

export function upgradeCreditDelta(fromTier: ReportTier, toTier: ReportTier): number {
  return TIER_CREDIT_COST[toTier] - TIER_CREDIT_COST[fromTier];
}

export function getUpgradePaths(currentTier: ReportTier): UpgradePath[] {
  if (currentTier === 'premium') {
    return [];
  }

  if (currentTier === 'mid') {
    return [
      {
        targetTier: 'premium',
        creditCost: upgradeCreditDelta('mid', 'premium'),
        label: `Upgrade to ${TIER_LABELS.premium}`,
      },
    ];
  }

  if (currentTier === 'basic') {
    return [
      {
        targetTier: 'mid',
        creditCost: upgradeCreditDelta('basic', 'mid'),
        label: `Upgrade to ${TIER_LABELS.mid}`,
      },
      {
        targetTier: 'premium',
        creditCost: upgradeCreditDelta('basic', 'premium'),
        label: `Upgrade to ${TIER_LABELS.premium}`,
      },
    ];
  }

  return [
    {
      targetTier: 'basic',
      creditCost: upgradeCreditDelta('trial', 'basic'),
      label: `Upgrade to ${TIER_LABELS.basic}`,
    },
    {
      targetTier: 'mid',
      creditCost: upgradeCreditDelta('trial', 'mid'),
      label: `Upgrade to ${TIER_LABELS.mid}`,
    },
    {
      targetTier: 'premium',
      creditCost: upgradeCreditDelta('trial', 'premium'),
      label: `Upgrade to ${TIER_LABELS.premium}`,
    },
  ];
}

export function nextTierForFeature(currentTier: ReportTier, feature: 'pdf' | 'rewrite' | 'target_role' | 'interview'): PaidReportTier {
  if (feature === 'pdf' && (currentTier === 'trial' || currentTier === 'basic')) {
    return 'mid';
  }
  if (feature === 'rewrite' && (currentTier === 'trial' || currentTier === 'basic')) {
    return 'mid';
  }
  if (feature === 'target_role' && currentTier !== 'premium') {
    return 'premium';
  }
  if (feature === 'interview' && currentTier !== 'premium') {
    return 'premium';
  }
  return 'premium';
}
