"""edit and write tools, sharing the line-ending preservation helpers."""

from __future__ import annotations

import asyncio
import errno
import os
import stat
from pathlib import Path

from ....state.types import ToolCapability
from .._base import Tool, ToolMode, absolute_path
from ._line_endings import (
    compile_crlf_pattern,
    detect_uniform_file_newline,
    detect_uniform_text_newline,
)

# ---- edit -----------------------------------------------------------------


def _span_eol(raw_text: str, start: int, end: int) -> str:
    """Choose the EOL to apply to LF newlines inserted into a matched span."""
    span = raw_text[start:end]
    if "\n" in span:
        return "\r\n" if detect_uniform_text_newline(span) == "\r\n" else "\n"
    # Single-line match: follow the enclosing line's terminator if it is CRLF.
    next_lf = raw_text.find("\n", end)
    if next_lf > 0 and raw_text[next_lf - 1] == "\r":
        return "\r\n"
    return "\n"


def edit_file(
    path: str,
    oldString: str,
    newString: str,
    replaceAll: bool = False,
) -> str:
    """Exact string replacement; oldString must be unique unless replaceAll=True."""
    if not isinstance(replaceAll, bool):
        raise ValueError("replaceAll must be a boolean")
    if not isinstance(oldString, str):
        raise ValueError("oldString must be a string")
    if not isinstance(newString, str):
        raise ValueError("newString must be a string")

    if oldString == newString:
        raise ValueError("No changes to apply: oldString and newString are identical.")
    if oldString == "":
        raise ValueError("oldString must not be empty. Use write to create or overwrite a file.")

    target = absolute_path(path)
    if not target.is_file():
        raise FileNotFoundError(f"File not found: {target}")
    raw_text = target.read_bytes().decode("utf-8")

    # Prefer an exact match so untouched bytes (including mixed EOLs and bare
    # CRs) are never rewritten and explicit EOL edits work directly.
    exact_count = raw_text.count(oldString)
    if exact_count > 0:
        if exact_count > 1 and not replaceAll:
            raise ValueError(
                f"Found {exact_count} matches for oldString, but expected exactly one. "
                "Add more surrounding context to make oldString unique, "
                "or set replaceAll=true to replace every occurrence."
            )
        replacements = exact_count if replaceAll else 1
        updated = (
            raw_text.replace(oldString, newString)
            if replaceAll
            else raw_text.replace(oldString, newString, 1)
        )
        target.write_bytes(updated.encode("utf-8"))
        suffix = "" if replacements == 1 else "s"
        return f"Edited {target} ({replacements} replacement{suffix})"

    # Fallback: match with only CRLF normalized to LF (bare CR stays literal),
    # splicing back untouched slices verbatim outside each matched span.
    pattern = compile_crlf_pattern(oldString)
    matches = list(pattern.finditer(raw_text))
    count = len(matches)
    if count == 0:
        raise ValueError(
            f"Could not find oldString in {target}. "
            "It must match exactly, including whitespace and indentation."
        )
    if count > 1 and not replaceAll:
        raise ValueError(
            f"Found {count} matches for oldString, but expected exactly one. "
            "Add more surrounding context to make oldString unique, "
            "or set replaceAll=true to replace every occurrence."
        )

    selected = matches if replaceAll else matches[:1]
    parts: list[str] = []
    cursor = 0
    for match in selected:
        orig_start, orig_end = match.span()
        parts.append(raw_text[cursor:orig_start])
        if "\r\n" in newString:
            replacement = newString
        else:
            eol = _span_eol(raw_text, orig_start, orig_end)
            replacement = newString if eol == "\n" else newString.replace("\n", eol)
        parts.append(replacement)
        cursor = orig_end
    parts.append(raw_text[cursor:])
    updated = "".join(parts)
    if updated == raw_text:
        raise ValueError("No changes to apply: oldString and newString are identical.")
    target.write_bytes(updated.encode("utf-8"))
    replacements = len(selected)
    suffix = "" if replacements == 1 else "s"
    return f"Edited {target} ({replacements} replacement{suffix})"


async def run_edit(
    path: str,
    oldString: str,
    newString: str,
    replaceAll: bool = False,
) -> str:
    """Tool entry: run the synchronous edit in a worker thread."""
    return await asyncio.to_thread(edit_file, path, oldString, newString, replaceAll)


EDIT_TOOL = Tool(
    name="edit",
    description=(
        "Replace exact text in an existing file inside cwd. Exclude "
        "line-number prefixes from read output. Prefer over shell sed/awk."
    ),
    parameters={
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute file path.",
            },
            "oldString": {
                "type": "string",
                "description": "Exact text to replace (unique unless replaceAll=true).",
            },
            "newString": {
                "type": "string",
                "description": "Replacement text (must differ).",
            },
            "replaceAll": {
                "type": "boolean",
                "description": "Replace every match (default false).",
            },
        },
        "required": ["path", "oldString", "newString"],
    },
    func=run_edit,
    capability=ToolCapability.WRITE,
    modes=(ToolMode.SERIAL,),
    path_args=("path",),
)


# ---- write ----------------------------------------------------------------


def _write_regular_bytes(target: Path, data: bytes) -> None:
    """Write ``data`` to a regular file without blocking on FIFOs/devices.

    On POSIX, O_NONBLOCK prevents open(2) from blocking on a FIFO, and O_TRUNC
    is deferred until fstat() confirms the descriptor is a regular file.
    """
    flags = os.O_WRONLY | os.O_CREAT | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(target, flags, 0o666)
    except OSError as exc:
        if exc.errno == errno.ENXIO and not target.is_file():
            raise ValueError(f"Target exists and is not a regular file: {target}") from exc
        raise
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"Target exists and is not a regular file: {target}")
        os.ftruncate(fd, 0)
        with os.fdopen(fd, "wb") as handle:
            fd = -1
            handle.write(data)
    finally:
        if fd >= 0:
            os.close(fd)


def write_file(path: str, content: str) -> str:
    """Write a file (overwrite existing content, create parent directories)."""
    if not isinstance(content, str):
        raise ValueError("content must be a string")
    target = absolute_path(path)
    if target.is_dir():
        raise IsADirectoryError(f"{target} is a directory")
    existed = target.exists()
    if existed and not target.is_file():
        raise ValueError(f"Target exists and is not a regular file: {target}")
    if existed and "\r" not in content:
        # Preserve CRLF only when the existing file is strictly uniform CRLF
        # and the caller sent pure LF content; mixed files, bare CRs, and
        # explicit CR/CRLF input are written verbatim.
        try:
            eol = detect_uniform_file_newline(target)
        except OSError:
            # Unreadable (for example, write-only): keep the caller's content
            # as-is instead of failing a write that does not need old bytes.
            pass
        else:
            if eol == "\r\n":
                content = content.replace("\n", "\r\n")
    target.parent.mkdir(parents=True, exist_ok=True)
    _write_regular_bytes(target, content.encode("utf-8"))
    action = "Wrote" if existed else "Created"
    return f"{action} file successfully: {target}"


async def run_write(path: str, content: str) -> str:
    """Tool entry: run the synchronous write in a worker thread."""
    return await asyncio.to_thread(write_file, path, content)


WRITE_TOOL = Tool(
    name="write",
    description=(
        "Create or overwrite a file inside cwd (creates parent dirs). "
        "Prefer edit for partial changes."
    ),
    parameters={
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Absolute file path",
            },
            "content": {"type": "string", "description": "Full content to write"},
        },
        "required": ["path", "content"],
    },
    func=run_write,
    capability=ToolCapability.WRITE,
    modes=(ToolMode.SERIAL,),
    path_args=("path",),
)
