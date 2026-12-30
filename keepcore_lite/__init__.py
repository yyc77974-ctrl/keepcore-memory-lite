"""Keepcore Memory Lite: free, open-source basic memory for AI agents.

Basic layered storage + bilingual lexical recall in one SQLite file,
zero runtime dependencies, offline by default.

This Lite edition intentionally does NOT include the full edition's
trust grading, verbatim provenance, state tracking, thorough deletion,
hybrid vector recall, or MCP server. See README for the comparison.
"""
from .store import LAYERS, LiteMemoryStore, MemoryStore

__all__ = ["LAYERS", "LiteMemoryStore", "MemoryStore"]
__version__ = "1.1.0"
