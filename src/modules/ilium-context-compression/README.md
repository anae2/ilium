# Ilium Context Compression Engine

A utility module for reducing token usage in Ilium agents by preserving relevant verbatim passages and compressing the remainder.

## Overview

This module provides a pipeline that:
1. Evaluates incoming content for relevance
2. Retains the most relevant verbatim passages
3. Compresses the remainder into concise summaries
4. Returns the combined result for reduced token usage

## Installation

This module is part of the Ilium system and requires no additional installation.

## Usage

```javascript
const { compress } = require('./index'); // Adjust path as needed

const content = "Your long-form content here...";
const compressed = compress(content);
```

## API

See [context-compression.md](../docs/context-compression.md) for detailed documentation.

## Testing

Run tests with:
```bash
# Follow Ilium's testing conventions
npm test
# or
yarn test
```

## Implementation Details

- **Relevance Scoring**: Currently uses keyword-based scoring (to be replaced with Helos-equivalent)
- **Summarization**: Currently uses extractive summarization (designed for pluggable LLM integration)
- **Chunking**: Simple word-based chunking approach