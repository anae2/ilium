"""
Excalidraw file reader for Helos.

Reads Obsidian Excalidraw plugin files (.excalidraw and .md with excalidraw frontmatter)
and extracts text elements, labels, and connections for knowledge indexing.

Excalidraw JSON structure:
{
  "type": "excalidraw",
  "version": 2,
  "elements": [
    { "type": "text", "text": "Hello", ... },
    { "type": "rectangle", "text": "Box label", ... },
    { "type": "arrow", "startBinding": {...}, "endBinding": {...}, ... },
    { "type": "ellipse", "text": "Circle", ... },
    { "type": "diamond", "text": "Decision", ... },
    { "type": "freedraw", ... },
    { "type": "image", ... },
    ...
  ],
  "appState": { ... },
  "files": { ... }
}

MD files with excalidraw have frontmatter like:
---
excalidraw-plugin: parsed
excalidraw-default-mode: view
excalidraw-export-dark: false
excalidraw-export-transparent: true
excalidraw-linkbutton-opacity: 0.5
excalidraw-onload-script: ""
excalidraw-link-prefix: "📍"
excalidraw-url-prefix: "🌐"
excalidraw-export-md: false
tags: [diagram, excalidraw]
---
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.thoth.excalidraw")


def read_excalidraw_file(path: Path) -> dict[str, Any] | None:
    """
    Read an .excalidraw file and extract structured knowledge.

    Returns:
        {
            "title": str,
            "text_elements": [{"text": str, "type": str, "id": str}],
            "connections": [{"from": str, "to": str, "label": str}],
            "all_text": str,  # concatenated text for indexing
            "element_count": int,
            "raw": dict,  # full JSON
        }
    """
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, Exception) as e:
        logger.warning(f"Failed to parse excalidraw file {path}: {e}")
        return None

    if not isinstance(raw, dict) or raw.get("type") != "excalidraw":
        logger.warning(f"Not a valid excalidraw file: {path}")
        return None

    elements = raw.get("elements", [])
    text_elements = []
    connections = []
    all_texts = []

    # Extract text from elements
    for elem in elements:
        elem_type = elem.get("type", "")
        elem_id = elem.get("id", "")
        text = ""

        if elem_type == "text":
            text = elem.get("text", "")
        elif elem_type in ("rectangle", "ellipse", "diamond", "polygon"):
            text = elem.get("text", "") or elem.get("label", {}).get("text", "")
        elif elem_type == "arrow":
            # Arrows connect elements — extract label
            label = elem.get("label", {})
            if isinstance(label, dict):
                text = label.get("text", "")
            elif isinstance(label, str):
                text = label

            # Track connections
            start = elem.get("startBinding", {}).get("elementId", "")
            end = elem.get("endBinding", {}).get("elementId", "")
            if start or end:
                connections.append({
                    "from": start,
                    "to": end,
                    "label": text,
                })

        if text and len(text.strip()) > 1:
            text_elements.append({
                "text": text.strip(),
                "type": elem_type,
                "id": elem_id,
            })
            all_texts.append(text.strip())

    # Build concatenated text for indexing
    all_text = "\n".join(all_texts)

    return {
        "title": path.stem,
        "text_elements": text_elements,
        "connections": connections,
        "all_text": all_text,
        "element_count": len(elements),
        "text_element_count": len(text_elements),
        "connection_count": len(connections),
        "raw": raw,
    }


def read_excalidraw_from_md(content: str) -> dict[str, Any] | None:
    """
    Read excalidraw data embedded in a markdown file.

    Obsidian Excalidraw plugin stores data in a specific markdown format:
    1. Frontmatter with excalidraw-plugin field
    2. '## Text Elements' section with text items (^ID format)
    3. Compressed JSON data in a code block (the actual diagram elements)
    """
    result = {
        "title": "",
        "text_elements": [],
        "connections": [],
        "all_text": "",
        "element_count": 0,
        "source": "md",
    }

    # Check for excalidraw frontmatter
    has_excalidraw = "excalidraw-plugin" in content[:2000].lower()

    # Also check for the 'Switch to EXCALIDRAW VIEW' marker
    has_excalidraw = has_excalidraw or "Switch to EXCALIDRAW VIEW" in content[:2000]

    if not has_excalidraw:
        return None

    result["has_excalidraw"] = True

    # Extract text elements from '## Text Elements' section
    text_section = re.search(r'## Text Elements\s*\n(.*?)(?=\n## |\Z)', content, re.DOTALL)
    if text_section:
        for line in text_section.group(1).splitlines():
            line = line.strip()
            if not line:
                continue
            # Match: 'Text content ^ID' or just 'Text content'
            m = re.match(r'^(.+?)\s*\^([a-zA-Z0-9]+)$', line)
            if m:
                text = m.group(1).strip()
                elem_id = m.group(2)
                result["text_elements"].append({"text": text, "id": elem_id, "type": "text"})
                result["all_text"] += text + "\n"
            else:
                result["text_elements"].append({"text": line, "id": "", "type": "text"})
                result["all_text"] += line + "\n"

    # Try to extract connections from the drawing data
    # Look for '## Drawing' or compressed JSON blocks
    compressed_blocks = re.findall(
        r'```compressed-json\s*\n(.*?)```',
        content,
        re.DOTALL,
    )

    total_elements = 0
    for block in compressed_blocks:
        try:
            import base64, zlib, json as json_mod
            # Obsidian excalidraw compresses data: base64(deflate(json))
            decoded = base64.b64decode(block.strip())
            decompressed = zlib.decompress(decoded, -15)  # raw deflate
            data = json_mod.loads(decompressed.decode('utf-8'))

            if isinstance(data, dict):
                elements = data.get("elements", [])
                total_elements += len(elements)
                # Extract text from decompressed elements
                for elem in elements:
                    elem_type = elem.get("type", "")
                    text = ""
                    if elem_type == "text":
                        text = elem.get("text", "")
                    elif elem_type in ("rectangle", "ellipse", "diamond", "polygon"):
                        text = elem.get("text", "")
                    elif elem_type == "arrow":
                        label = elem.get("label", {})
                        if isinstance(label, dict):
                            text = label.get("text", "")
                        start = elem.get("startBinding", {}).get("elementId", "")
                        end = elem.get("endBinding", {}).get("elementId", "")
                        if start or end:
                            result["connections"].append({
                                "from": start, "to": end, "label": text
                            })

                    if text and len(text.strip()) > 1:
                        if not any(e["text"] == text for e in result["text_elements"]):
                            result["text_elements"].append({
                                "text": text.strip(),
                                "id": elem.get("id", ""),
                                "type": elem_type,
                            })
                            result["all_text"] += text.strip() + "\n"

        except Exception as e:
            # If decompression fails, still return what we have from text elements
            pass

    result["element_count"] = len(result["text_elements"]) + total_elements
    return result


def _parse_excalidraw_data(data: dict) -> dict[str, Any] | None:
    """Parse excalidraw JSON data into structured knowledge."""
    if not isinstance(data, dict):
        return None

    elements = data.get("elements", [])
    text_elements = []
    connections = []
    all_texts = []

    for elem in elements:
        elem_type = elem.get("type", "")
        text = ""

        if elem_type == "text":
            text = elem.get("text", "")
        elif elem_type in ("rectangle", "ellipse", "diamond", "polygon"):
            text = elem.get("text", "")
        elif elem_type == "arrow":
            label = elem.get("label", {})
            if isinstance(label, dict):
                text = label.get("text", "")
            start = elem.get("startBinding", {}).get("elementId", "")
            end = elem.get("endBinding", {}).get("elementId", "")
            if start or end:
                connections.append({"from": start, "to": end, "label": text})

        if text and len(text.strip()) > 1:
            text_elements.append({"text": text.strip(), "type": elem_type})
            all_texts.append(text.strip())

    return {
        "text_elements": text_elements,
        "connections": connections,
        "all_text": "\n".join(all_texts),
        "element_count": len(elements),
    }


def scan_vault_for_excalidraw(vault_path: str | Path) -> list[dict[str, Any]]:
    """
    Scan the entire vault for excalidraw files and embedded excalidraw data.

    Returns a list of parsed excalidraw documents.
    """
    vault = Path(vault_path)
    results = []

    # 1. Find standalone .excalidraw files
    for path in vault.rglob("*.excalidraw"):
        try:
            parsed = read_excalidraw_file(path)
            if parsed:
                parsed["file_path"] = str(path.relative_to(vault))
                parsed["file_type"] = "excalidraw"
                results.append(parsed)
                logger.info(f"Read excalidraw: {path.name} ({parsed['text_element_count']} text elements)")
        except Exception as e:
            logger.warning(f"Failed to read {path}: {e}")

    # 2. Find .md files with excalidraw data
    for path in vault.rglob("*.md"):
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
            parsed = read_excalidraw_from_md(content)
            if parsed:
                parsed["file_path"] = str(path.relative_to(vault))
                parsed["file_type"] = "md_excalidraw"
                parsed["title"] = path.stem
                results.append(parsed)
                logger.info(f"Read embedded excalidraw: {path.name}")
        except Exception as e:
            logger.warning(f"Failed to read {path}: {e}")

    logger.info(f"Excalidraw scan complete: {len(results)} files found")
    return results


def extract_excalidraw_knowledge(vault_path: str | Path) -> dict[str, Any]:
    """
    Extract all knowledge from excalidraw files in the vault.

    Returns structured knowledge suitable for indexing in ChromaDB.
    """
    files = scan_vault_for_excalidraw(vault_path)

    all_text_elements = []
    all_connections = []
    all_text = []
    documents = []

    for f in files:
        # Create a searchable document from each excalidraw file
        doc_text = f"# {f['title']}\n\n"
        for elem in f.get("text_elements", []):
            doc_text += f"- {elem['text']}\n"
        if f.get("connections"):
            doc_text += "\n## Connections\n"
            for conn in f.get("connections", []):
                doc_text += f"- {conn['from']} → {conn['to']}"
                if conn.get("label"):
                    doc_text += f" ({conn['label']})"
                doc_text += "\n"

        documents.append({
            "path": f["file_path"],
            "title": f["title"],
            "text": doc_text,
            "element_count": f.get("element_count", 0),
            "text_element_count": f.get("text_element_count", 0),
            "connection_count": f.get("connection_count", 0),
        })

        all_text_elements.extend(f.get("text_elements", []))
        all_connections.extend(f.get("connections", []))
        if f.get("all_text"):
            all_text.append(f["all_text"])

    return {
        "files_found": len(files),
        "documents": documents,
        "total_text_elements": len(all_text_elements),
        "total_connections": len(all_connections),
        "all_text": "\n".join(all_text),
    }
