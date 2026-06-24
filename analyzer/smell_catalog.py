from typing import Any, Dict

from analyzer.base_analyzer import CodeSmell

SMELL_CATALOG: Dict[str, Dict[str, Any]] = {
    "Inappropriate Naming": {
        "suggestion": "Rename to descriptive snake_case names that reveal intent.",
    },
    "Comments": {
        "suggestion": "Delete commented-out code; convert TODOs into tracked tasks.",
    },
    "Dead Code": {
        "suggestion": "Remove unused imports, unreachable statements, and stub pass-only functions.",
    },
    "Duplicate Code": {
        "suggestion": "Extract shared logic into one function or base class (Extract Method / Pull Up).",
    },
    "Primitive Obsession": {
        "suggestion": "Introduce small value objects or dataclasses instead of passing many primitives.",
    },
    "Large Class": {
        "suggestion": "Extract Class by responsibility; keep each class focused on one reason to change.",
    },
    "God Class": {
        "suggestion": "Split the god class into collaborators; apply Single Responsibility Principle aggressively.",
    },
    "Lazy Class": {
        "suggestion": "Move behavior into the class or collapse it if it only holds data elsewhere.",
    },
    "Middle Man": {
        "suggestion": "Remove the delegating method and let callers use the object directly (Hide Delegate).",
    },
    "Data Clump": {
        "suggestion": "Introduce a parameter object or dataclass for parameters that travel together.",
    },
    "Data Class": {
        "suggestion": "Move behavior that operates on the data into the class (Encapsulate Field).",
    },
    "Long Method": {
        "suggestion": "Extract Method: break into smaller functions with clear names.",
    },
    "Long Parameter List": {
        "suggestion": "Introduce Parameter Object or preserve whole object instead of many fields.",
    },
    "Switch Statements": {
        "suggestion": "Replace with polymorphism, dict dispatch, or stricter domain types.",
    },
    "Speculative Generality": {
        "suggestion": "Remove unused abstractions, parameters, and one-off abstract bases (YAGNI).",
    },
    "Oddball Solution": {
        "suggestion": "Align this method with the dominant pattern used by sibling methods.",
    },
    "Feature Envy": {
        "suggestion": "Move Method to the class whose data is accessed most often.",
    },
    "Refused Bequest": {
        "suggestion": "Replace inheritance with composition or redefine the interface hierarchy.",
    },
    "Contrived Complexity": {
        "suggestion": "Flatten nesting, remove nested functions, and simplify conditionals.",
    },
    "Divergent Change": {
        "suggestion": "Split the class so each part changes for only one kind of request.",
    },
    "Shotgun Surgery": {
        "suggestion": "Consolidate scattered logic into one module or Move Method to a central place.",
    },
    "Complex Method": {
        "suggestion": "Lower cyclomatic complexity via Extract Method and guard clauses.",
    },
    "Empty Except": {
        "suggestion": "Catch specific exceptions, log, and handle or re-raise appropriately.",
    },
    "Trailing Whitespace": {
        "suggestion": "Strip trailing spaces and tabs from each line.",
    },
    "Extra Blank Lines": {
        "suggestion": "Collapse runs of more than two consecutive blank lines down to two.",
    },
    "Missing Final Newline": {
        "suggestion": "End the file with a single newline character.",
    },
    "Syntax Error": {
        "suggestion": "Fix the syntax error before running other checks.",
    },
    "File Access Error": {
        "suggestion": "Ensure the file exists and is readable.",
    },
    "Long Line": {
        "suggestion": "Break the line into smaller expressions or extract a well-named variable.",
    },
    "Long File": {
        "suggestion": "Split the file into focused modules by responsibility.",
    },
    "Deep Nesting": {
        "suggestion": "Use guard clauses, early returns, or extract nested logic into functions.",
    },
    "Magic Number": {
        "suggestion": "Replace unexplained literals with named constants.",
    },
}


def enrich_smell(smell: CodeSmell) -> CodeSmell:
    """Attach refactoring suggestion from the catalog (always applied when defined)."""
    entry = SMELL_CATALOG.get(smell.smell_type, {})
    catalog_text = entry.get("suggestion")
    if catalog_text:
        smell.suggestion = catalog_text
    elif not smell.suggestion:
        smell.suggestion = "Review this location and apply a targeted refactoring."
    return smell
