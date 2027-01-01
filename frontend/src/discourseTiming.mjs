export function clauseAtMediaTime(clauses, seconds) {
  const alignedTime = alignedMediaTime(seconds);
  return clauses.find(clause => alignedTime >= clause.source_start && alignedTime < clause.source_end);
}

export function alignedMediaTime(seconds) {
  // A decoded seek can land a fraction of a millisecond below the requested
  // timestamp. Use the same tolerance at both edges to keep half-open ranges.
  return seconds + .0005;
}
