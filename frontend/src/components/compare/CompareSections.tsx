import Link from 'next/link';
import type { ReactNode } from 'react';

type CompareLockedSectionProps = {
  title: string;
  description: string;
  unlockLabel?: string;
  children?: ReactNode;
};

export function CompareLockedSection({
  title,
  description,
  unlockLabel = 'Upgrade to Premium',
  children,
}: CompareLockedSectionProps) {
  return (
    <div className="compare-locked-section">
      {children ? (
        <div className="compare-locked-section__preview" aria-hidden="true">
          {children}
        </div>
      ) : null}
      <div className="compare-locked-section__overlay">
        <p className="eyebrow">{unlockLabel}</p>
        <h3>{title}</h3>
        <p>{description}</p>
        <Link href="/account?tab=plans" className="button button--primary">
          View plans
        </Link>
      </div>
    </div>
  );
}

type CompareKeywordListProps = {
  title: string;
  items: string[];
  tone?: 'gain' | 'loss' | 'neutral';
  emptyLabel?: string;
};

export function CompareKeywordList({ title, items, tone = 'neutral', emptyLabel = 'None' }: CompareKeywordListProps) {
  return (
    <article className={`compare-diff-list compare-diff-list--${tone}`}>
      <h3>{title}</h3>
      {items.length ? (
        <ul>
          {items.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className="compare-diff-list__empty">{emptyLabel}</p>
      )}
    </article>
  );
}

export function formatDelta(value: number | null | undefined, suffix = '%'): string {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    return 'n/a';
  }
  return `${value >= 0 ? '+' : ''}${value}${suffix}`;
}
