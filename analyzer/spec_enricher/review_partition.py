"""Deterministic, bounded coverage of pinned review blocks."""

from __future__ import annotations


def partition_blocks(blocks, max_bytes):
    """Keep each original block intact and in source order; return None if it cannot fit."""
    chunks, current, size = [], [], 0
    for block in blocks:
        length = len(block.text.encode("utf-8"))
        if length > max_bytes:
            return None
        if current and size + length > max_bytes:
            chunks.append(current)
            current, size = [], 0
        current.append(block)
        size += length
    if current:
        chunks.append(current)
    return chunks


def cited_block_ids(output):
    """Collect only explicitly cited source blocks from a validated model output."""
    result = set()
    for item in (*getattr(output, "facts", ()), *getattr(output, "judgments", ()),
                 *getattr(output, "conflicts", ())):
        result.update(citation.block_id for citation in item.evidence)
    return result


def representative_citations(outputs, *, collection, key_field, key, value_field, values):
    """Retain one exact citation for each opposing interpretation, when present."""
    result = []
    for value in values:
        citations = (citation for output in outputs for item in getattr(output, collection)
                     if getattr(item, key_field) == key and getattr(item, value_field) == value
                     for citation in item.evidence)
        citation = next(citations, None)
        if citation is not None:
            result.append(citation)
    return result
