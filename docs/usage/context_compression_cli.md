# Context Compression Engine CLI Guide

## Running the compressor
```bash
python -m ilium_context_compression compress --input path/to/large_document.md --output path/to/compressed.md
```

## Options
- `--k` (default 5): number of top verbatim chunks to retain.
- `--max-tokens` (default 200): max tokens for the generated summary.

## Integration
The compressor is automatically invoked by the Helos dispatcher for any payload larger than 2 KB. You can also call it manually as shown above.
