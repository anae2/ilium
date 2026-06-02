// Initial implementation using simple keyword matching
// Will be replaced with Helos-equivalent when available

function scoreRelevance(text, queryContext = "") {
  // Simple TF-IDF inspired scoring
  // In production, this would use the Helos relevance scoring
  if (!queryContext.trim()) return 0.5; // Neutral score if no query
  
  const queryTerms = new Set(queryContext.toLowerCase().split(/\s+/));
  const textTerms = text.toLowerCase().split(/\s+/);
  
  if (queryTerms.size === 0) return 0.5; // Neutral score if no query terms
  
  let matches = 0;
  for (const term of textTerms) {
    if (queryTerms.has(term)) matches++;
  }
  
  return Math.min(matches / queryTerms.size, 1.0);
}

function topVerbatim(chunks, k = 5) {
  const scores = chunks.map(chunk => scoreRelevance(chunk));
  const topIdxs = scores
    .map((score, index) => ({ score, index }))
    .sort((a, b) => b.score - a.score)
    .slice(0, k)
    .map(item => item.index);
  return topIdxs.map(index => chunks[index]);
}

module.exports = { scoreRelevance, topVerbatim };