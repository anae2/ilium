const { compress } = require('../index');
const { scoreRelevance, topVerbatim } = require('../relevance');
const { summarize } = require('../summary');

describe('Ilium Context Compression Engine', () => {
  describe('Relevance Scoring', () => {
    test('scores relevance based on keyword matching', () => {
      const text1 = "The quick brown fox jumps over the lazy dog";
      const text2 = "A fast brown animal leaps above a sleepy canine";
      const query = "quick fox";
      
      const score1 = scoreRelevance(text1, query);
      const score2 = scoreRelevance(text2, query);
      
      // text1 should have higher relevance as it contains exact matches
      expect(score1).toBeGreaterThan(score2);
    });
    
    test('returns neutral score for empty query', () => {
      const text = "Any text content";
      const score = scoreRelevance(text, "");
      expect(score).toBe(0.5);
    });
    
    test('identifies top verbatim chunks', () => {
      const chunks = [
        "The quick brown fox",
        "Jumps over lazy dog", 
        "Quick fox summary",
        "Completely unrelated text"
      ];
      
      const top = topVerbatim(chunks, 2);
      // Should return chunks with "quick" and "fox"
      expect(top.length).toBe(2);
      expect(top.some(chunk => chunk.includes("quick") && chunk.includes("fox"))).toBe(true);
    });
  });
  
  describe('Summarization', () => {
    test('returns original text if shorter than max sentences', () => {
      const shortText = "This is one sentence.";
      const summary = summarize(shortText, { maxSentences: 3 });
      expect(summary).toBe(shortText);
    });
    
    test('extracts key sentences from longer text', () => {
      const longText = "First sentence. Second sentence with important info. Third sentence. Fourth sentence with more details. Fifth sentence.";
      const summary = summarize(longText, { maxSentences: 2 });
      
      // Should return 2 sentences
      const sentenceCount = summary.split(/[.!?]+/).filter(s => s.trim().length > 0).length;
      expect(sentenceCount).toBeLessThanOrEqual(2);
      expect(summary.length).toBeLessThan(longText.length);
    });
  });
  
  describe('Pipeline Compression', () => {
    test('compresses text by keeping verbatim and summarizing remainder', () => {
      // Create content with clear repetition to ensure multiple chunks
      const repetitivePart = "This is repetitive content that will be summarized. ";
      const content = "The quick brown fox jumps over the lazy dog. " + 
                     repetitivePart.repeat(20) + // This will create multiple chunks
                     "Final important point about the fox.";
      
      const compressed = compress(content, { verbatimCount: 2, chunkSize: 50 }); // Smaller chunk size to force multiple chunks
      
      // Should contain the verbatim chunks plus a summary
      expect(compressed).toContain("The quick brown fox jumps over the lazy dog");
      // Should have multiple parts when split by double newline (verbatim + summary)
      const parts = compressed.split('\n\n');
      expect(parts.length).toBeGreaterThan(1);
    });
    
    test('reduces text length for verbose input', () => {
      const verboseContent = " ".repeat(100); // Create verbose content
      const meaningfulContent = "The quick brown fox jumps over the lazy dog. " + 
                               verboseContent + 
                               "Important conclusion here.";
      
      const compressed = compress(meaningfulContent, { verbatimCount: 2 });
      
      // Compressed version should be significantly shorter
      expect(compressed.length).toBeLessThan(meaningfulContent.length);
    });
    
    test('handles edge cases gracefully', () => {
      expect(compress("", { verbatimCount: 5 })).toBe("");
      expect(compress("Short text", { verbatimCount: 5 })).toBe("Short text");
    });
  });
});