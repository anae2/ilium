// Initial implementation using extractive summarization
// Designed to accept pluggable summarization functions

function summarize(text, options = {}) {
  const { maxSentences = 3, relevanceThreshold = 0.3 } = options;
  
  // Simple extractive summarization: score sentences by position and length
  const sentences = text.match(/[^.!?]+[.!?]+/g) || [text];
  if (sentences.length <= maxSentences) return text;
  
  // Score sentences (simple implementation - can be enhanced)
  const scoredSentences = sentences.map((sentence, index) => {
    // Position bias: favor beginning and end
    const positionScore = 1 - Math.abs(0.5 - index / sentences.length) * 0.5;
    // Length bias: prefer medium-length sentences
    const lengthScore = Math.min(sentence.length / 100, 1);
    return {
      sentence,
      score: (positionScore + lengthScore) / 2,
      index
    };
  });
  
  // Sort by score and take top sentences
  const topSentences = scoredSentences
    .filter(item => item.score >= relevanceThreshold)
    .sort((a, b) => b.score - a.score)
    .slice(0, maxSentences)
    .sort((a, b) => a.index - b.index) // Restore original order
    .map(item => item.sentence);
  
  return topSentences.join(' ');
}

// Interface for pluggable summarization
function setSummarizationFunction(fn) {
  module.exports.summarize = fn;
}

module.exports = { summarize, setSummarizationFunction };