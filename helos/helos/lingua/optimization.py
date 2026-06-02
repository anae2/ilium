from __future__ import annotations


def compress(prompt: str, max_tokens: int = 4096) -> str:
    if len(prompt.split()) > max_tokens:
        words = prompt.split()
        return " ".join(words[:max_tokens])
    return prompt
