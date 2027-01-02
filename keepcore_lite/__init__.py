"""Keepcore Memory Lite: free, open-source basic memory for AI agents.

Basic layered storage + bilingual lexical recall in one SQLite file,
zero runtime dependencies, offline by default.

Lite includes simple trust grading (0-3), basic provenance
(source / speaker / verbatim quote), and correction superseding for a
few single-valued slots. It intentionally does NOT include the full
edition's finer trust levels, automatic state tracking with undo,
thorough deletion, hybrid vector recall, live UI, or MCP server.
See README for the comparison.
"""
from .store import (EMOTIONS, LAYERS, TRUST_LEVELS, LiteMemoryStore,
                    MemoryStore, tag_emotion)

__all__ = ["EMOTIONS", "LAYERS", "TRUST_LEVELS", "LiteMemoryStore",
           "MemoryStore", "tag_emotion"]
__version__ = "1.3.2"
