import { describe, expect, it } from 'vitest';
import { needsPremiumTargetPostingSelection } from './reportTargetPosting';

describe('needsPremiumTargetPostingSelection', () => {
  it('returns false for non-premium tiers', () => {
    expect(
      needsPremiumTargetPostingSelection('mid', ['Posting one', 'Posting two'], null),
    ).toBe(false);
  });

  it('returns false when only one posting exists', () => {
    expect(needsPremiumTargetPostingSelection('premium', ['Posting one'], null)).toBe(false);
  });

  it('returns true for premium reports with multiple postings and no saved index', () => {
    expect(
      needsPremiumTargetPostingSelection('premium', ['Posting one', 'Posting two'], null),
    ).toBe(true);
  });

  it('returns false when a target posting index is already saved', () => {
    expect(
      needsPremiumTargetPostingSelection('premium', ['Posting one', 'Posting two'], 1),
    ).toBe(false);
  });
});
