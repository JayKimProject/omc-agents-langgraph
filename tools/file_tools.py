"""File I/O tools — LangChain @tool functions (OMC Storage interface)."""

from __future__ import annotations

import os

from langchain_core.tools import tool

OUTPUT_DIR = "output"


@tool
def write_file(filename: str, content: str) -> str:
    """
    Write `content` to OUTPUT_DIR/filename.

    Args:
        filename: File name (e.g. "research_data.md"). Path traversal is prevented.
        content:  Full text content to write.

    Returns:
        Confirmation string with the path written and byte count.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    safe_name = os.path.basename(filename)
    path = os.path.join(OUTPUT_DIR, safe_name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return f"Written {len(content)} bytes to {path}"


@tool
def read_file(filename: str) -> str:
    """
    Read and return the contents of OUTPUT_DIR/filename.

    Args:
        filename: File name to read (e.g. "research_data.md").

    Returns:
        File contents as a string, or an error message if not found.
    """
    safe_name = os.path.basename(filename)
    path = os.path.join(OUTPUT_DIR, safe_name)
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except FileNotFoundError:
        return f"File not found: {path}"
