# Ilium Context Compression Engine

## Overview

The Context Compression Engine is a utility designed to reduce token usage for Ilium agents by preserving the most relevant verbatim passages and compressing the remainder into concise summaries.

## Installation

The Context Compression Engine is included as part of the Ilium system. No additional installation is required.

## Usage

### Basic Usage

```javascript
const { compress } = require('../../modules/ilium-context-compression');

const content = "Your long-form content here...";
const compressed = compress(content);
console.log(compressed);
```

### Advanced Configuration

```javascript
const { compress } = require('../../modules/ilium-context-compression');

const options = {
  verbatimCount: 5,    // Number of verbatim passages to preserve
  chunkSize: 100       // Size of text chunks for processing (in words)
};

const compressed = compress(content, options);
```

## API

### `compress(content, options)`

Main function to compress content.

**Parameters:**
- `content` (string): The text content to compress
- `options` (Object): Configuration options
  - `verbatimCount` (number): Number of top-relevance chunks to keep verbatim (default: 5)
  - `chunkSize` (number): Size of chunks for processing (default: 100 words)

**Returns:**
- (string): Compressed content with verbatim passages followed by a summary

### Component Functions

For advanced usage, individual components can be accessed:

```javascript
const { relevance, summary, pipeline } = require('../../modules/ilium-context-compression');

// Direct relevance scoring
const { scoreRelevance, topVerbatim } = relevance;

// Direct summarization
const { summarize, setSummarizationFunction } = summary;

// Direct pipeline access
const { compress, splitIntoChunks } = pipeline;
```

## How It Works

1. **Chunking**: Content is divided into word-based chunks
2. **Relevance Scoring**: Each chunk is scored for relevance using keyword matching
3. **Verbatim Selection**: Top-scoring chunks are preserved verbatim
4. **Summarization**: Remaining chunks are combined and summarized
5. **Output**: Verbatim passages are returned followed by the summary

## Customization

### Relevance Scoring

The current implementation uses simple keyword matching. To replace with a more sophisticated scoring algorithm (such as the Helos equivalent when available):

```javascript
const { setSummarizationFunction } = require('../../modules/ilium-context-compression/summary');

// Replace summarization function
setSummarizationFunction(myCustomSummarizer);
```

### Summarization

The current implementation uses extractive summarization. To replace with LLM-based summarization:

```javascript
const { setSummarizationFunction } = require('../../modules/ilium-context-compression/summary');

// Replace summarization function
setSummarizationFunction(async (text) => {
  // Call your LLM summarization service here
  return await llmSummarize(text);
});
```

## Integration with Ilium Agents

Agents can import and use the compression engine directly:

```javascript
class MyAgent extends BaseAgent {
  async processData(rawData) {
    // Compress large data before processing
    const { compress } = require('../../modules/ilium-context-compression');
    const compressedData = compress(rawData);
    
    // Process the compressed data
    return await this.analyze(compressedData);
  }
}
```

## Performance Considerations

- The compression engine adds minimal overhead to agent processing
- For very large texts, consider adjusting `chunkSize` and `verbatimCount` parameters
- The engine is designed to be called synchronously for simplicity

## Testing

Unit tests are located in `src/modules/ilium-context-compression/__tests__/compression.test.js`

Run tests with your preferred testing framework (following Ilium's testing conventions).

## Future Enhancements

1. **Helos Integration**: Replace keyword-based relevance scoring with Helos-equivalent when available
2. **LLM Summarization**: Integrate with local LLM or OpenRouter for abstractive summarization
3. **Semantic Chunking**: Improve chunking to respect semantic boundaries
4. **Configurable Thresholds**: Add more fine-tuning options for relevance and summarization