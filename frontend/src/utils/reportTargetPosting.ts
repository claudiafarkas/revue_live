/** Whether a Premium report still needs an explicit primary posting choice. */
export function needsPremiumTargetPostingSelection(
  reportTier: string | undefined,
  postings: string[] | undefined,
  targetPostingIndex: number | null | undefined,
): boolean {
  if (reportTier !== 'premium') {
    return false;
  }

  const filledPostings = (postings ?? []).filter((posting) => posting.trim().length > 0);
  if (filledPostings.length <= 1) {
    return false;
  }

  return targetPostingIndex == null;
}
