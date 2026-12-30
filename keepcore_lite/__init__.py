"""Keepcore Memory Lite: free, open-source basic memory for AI agents.

Basic layered storage + bilingual lexical recall in one SQLite file,
zero runtime dependencies, offline by default.

This Lite edition intentionally does NOT include the full edition's
trust grading, verbatim provenance, automatic state tracking with undo,
thorough deletion, hybrid vector recall, live UI, or MCP server. See README for the comparison.
"""
from .store import EMOTIONS, LAYERS, LiteMemoryStore, MemoryStore, tag_emotion

__all__ = ["EMOTIONS", "LAYERS", "LiteMemoryStore", "MemoryStore", "tag_emotion"]
__version__ = "1.2.0"
