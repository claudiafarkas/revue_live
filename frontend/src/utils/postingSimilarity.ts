function tokenize(text: string): Set<string> {
  const words = text.toLowerCase().match(/\b[a-z]{3,}\b/g) ?? [];
  return new Set(words);
}

function jaccardSimilarity(left: Set<string>, right: Set<string>): number {
  if (left.size === 0 && right.size === 0) {
    return 0;
  }

  let intersection = 0;
  for (const word of left) {
    if (right.has(word)) {
      intersection += 1;
    }
  }

  const union = left.size + right.size - intersection;
  return union === 0 ? 0 : intersection / union;
}

/** Pick the posting most representative of the group (highest avg similarity to others). */
export function inferTargetPostingIndex(postings: string[]): number {
  const filled = postings
    .map((text, index) => ({ index, tokens: tokenize(text.trim()) }))
    .filter((entry) => entry.tokens.size > 0);

  if (filled.length === 0) {
    return 0;
  }

  if (filled.length === 1) {
    return filled[0].index;
  }

  let bestIndex = filled[0].index;
  let bestScore = -1;

  for (const candidate of filled) {
    const others = filled.filter((entry) => entry.index !== candidate.index);
    const averageSimilarity =
      others.reduce((sum, other) => sum + jaccardSimilarity(candidate.tokens, other.tokens), 0) /
      others.length;

    if (averageSimilarity > bestScore) {
      bestScore = averageSimilarity;
      bestIndex = candidate.index;
    }
  }

  return bestIndex;
}
