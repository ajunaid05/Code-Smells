"""Language detection from file extensions for multi-language scanning."""

from __future__ import annotations

import os
from typing import Dict, Optional, Set

# Canonical language id -> file extensions (lowercase, with dot)
LANGUAGE_EXTENSIONS: Dict[str, tuple[str, ...]] = {
    "python": (".py", ".pyw", ".pyi"),
    "javascript": (".js", ".jsx", ".mjs", ".cjs"),
    "typescript": (".ts", ".tsx", ".mts", ".cts"),
    "java": (".java",),
    "kotlin": (".kt", ".kts"),
    "csharp": (".cs",),
    "c": (".c", ".h"),
    "cpp": (".cpp", ".cc", ".cxx", ".hpp", ".hh", ".hxx", ".inl"),
    "go": (".go",),
    "rust": (".rs",),
    "ruby": (".rb", ".rake", ".gemspec"),
    "php": (".php",),
    "swift": (".swift",),
    "scala": (".scala", ".sc"),
    "r": (".r", ".R"),
    "objc": (".m", ".mm"),
    "sql": (".sql",),
    "shell": (".sh", ".bash", ".zsh"),
    "powershell": (".ps1", ".psm1"),
    "lua": (".lua",),
    "perl": (".pl", ".pm"),
    "vue": (".vue", ".svelte"),
    "html": (".html", ".htm"),
    "css": (".css", ".scss", ".sass", ".less"),
    "dart": (".dart",),
    "groovy": (".groovy",),
    "elixir": (".ex", ".exs"),
    "haskell": (".hs", ".lhs"),
    "clojure": (".clj", ".cljs", ".cljc"),
    "fsharp": (".fs", ".fsx"),
    "vb": (".vb",),
    "zig": (".zig",),
}

EXTENSION_TO_LANGUAGE: Dict[str, str] = {}
for lang_id, exts in LANGUAGE_EXTENSIONS.items():
    for ext in exts:
        EXTENSION_TO_LANGUAGE[ext] = lang_id

# Non-source assets — never scanned
SKIP_EXTENSIONS: Set[str] = {
    ".json",
    ".xml",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".cfg",
    ".md",
    ".markdown",
    ".txt",
    ".rst",
    ".csv",
    ".tsv",
    ".lock",
    ".sum",
    ".mod",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".ico",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".7z",
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".pyc",
    ".pyo",
    ".class",
    ".jar",
    ".war",
    ".min.js",
    ".min.css",
    ".map",
    ".wasm",
    ".bin",
    ".dat",
    ".env",
    ".gitignore",
    ".dockerignore",
}

SCANNABLE_EXTENSIONS: Set[str] = set(EXTENSION_TO_LANGUAGE.keys())


def file_extension(path: str) -> str:
    return os.path.splitext(path)[1].lower()


def detect_language(path: str) -> Optional[str]:
    """
    Return a language id for scannable source files, or None to skip.
    Unknown extensions that look like source files use the generic profile.
    """
    ext = file_extension(path)
    if not ext:
        return None
    if ext in SKIP_EXTENSIONS:
        return None
    if ext in EXTENSION_TO_LANGUAGE:
        return EXTENSION_TO_LANGUAGE[ext]
    # e.g. .erl, .nim, .v — heuristic rules without a dedicated parser
    stem = ext[1:]
    if stem.isalnum() and 1 <= len(stem) <= 10:
        return "generic"
    return None


def is_python(path: str) -> bool:
    return detect_language(path) == "python"


def is_scannable(path: str) -> bool:
    return detect_language(path) is not None


def language_display_name(language_id: str) -> str:
    if language_id == "generic":
        return "Generic"
    return language_id.replace("_", " ").title()
