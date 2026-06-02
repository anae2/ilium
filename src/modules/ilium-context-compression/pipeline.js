const { topVerbatim } = require('./relevance');
const { summarize } = require('./summary');

function splitIntoChunks(text, chunkSize = 100) {
  // Simple word-based chunking
  const words = text.split(/\s+/);
  const chunks = [];
  
  for (let i = 0; i < words.length; i += chunkSize) {
    chunks.push(words.slice(i, i + chunkSize).join(' '));
  }
  
  return chunks;
}

function compress(content, options = {}) {
  const { verbatimCount = 5, chunkSize = 100 } = options;
  
  if (!content.trim()) return '';
  
  const chunks = splitIntoChunks(content, chunkSize);
  
  // Handle case where we have fewer chunks than requested verbatim count
  const actualVerbatimCount = Math.min(verbatimCount, chunks.length);
  const verbatim = topVerbatim(chunks, actualVerbatimCount);
  const verbatimSet = new Set(verbatim);
  const remainder = chunks.filter(chunk => !verbatimSet.has(chunk));
  
  // Join remainder and summarize if there's anything left
  let summary = '';
  if (remainder.length > 0) {
    const remainderText = remainder.join(' ');
    summary = remainderText ? summarize(remainderText, options) : '';
  }
  
  // Return verbatim chunks followed by summary if it exists
  const resultParts = [...verbatim];
  if (summary.trim()) {
    resultParts.push(summary);
  }
  
  return resultParts.filter(Boolean).join('\n\n');
}

module.exports = { compress };