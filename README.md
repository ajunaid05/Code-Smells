# Code Smell Detector

This project detects code smells from one language only: Python.

---

## Table of contents

1. [Architecture overview](#architecture-overview)
2. [Code smell detection logic](CODE_SMELL_DETECTION.md) — how each smell is detected
3. [Project layout](#project-layout)
4. [Core data model](#core-data-model)
5. [Detection logic (every smell)](#detection-logic-every-smell)
6. [GUI workflow and severity colors](#gui-workflow-and-severity-colors)
7. [How to run](#how-to-run)
8. [Extending the tool](#extending-the-tool)

---

## Architecture overview

The system follows a **layered, plugin-style pipeline**:

| Layer | Responsibility | Key modules |
|-------|----------------|-------------|
| **Presentation** | Folder pick, scan, findings list, editor, refactoring suggestions | `gui.py` |
| **Orchestration** | Walk scannable source files, parse Python AST, run analyzers | `utils/project_analyzer.py`, `main.py` |
| **Detection** | One class per smell family; `analyze()` per file, `finalize()` cross-file | `analyzer/*.py` |
| **Enrichment** | Attach refactoring suggestion text from catalog | `analyzer/smell_catalog.py` |
| **Infrastructure** | Read/parse files, normalize paths | `utils/parser.py`, `utils/paths.py` |

### High-level component diagram

Copy this into any Mermaid viewer (or draw boxes with the same arrows):

```mermaid
flowchart TB
    subgraph UI["Presentation Layer"]
        GUI["gui.py\nSmellDetectorGUI"]
    end

    subgraph Entry["Entry Point"]
        MAIN["main.py\nbuild_registry()"]
    end

    subgraph Orchestration["Orchestration Layer"]
        SCAN["utils/analysis.py\nscan_directory()"]
        AF["utils/analysis.py\nanalyze_file()"]
        PARSER["utils/parser.py\nparse_file()"]
        PATHS["utils/paths.py\nnormalize_path()"]
    end

    subgraph Detection["Detection Layer"]
        REG["analyzer/smell_registry.py\nSmellRegistry"]
        A1["NamingSmellAnalyzer"]
        A2["DeadCodeSmellAnalyzer"]
        A3["DataClumpsAnalyzer"]
        AN["… 15+ more analyzers"]
    end

    subgraph Enrichment["Enrichment Layer"]
        CAT["analyzer/smell_catalog.py\nSMELL_CATALOG + enrich_smell()"]
    end

    MAIN --> REG
    MAIN --> GUI
    GUI -->|background thread| SCAN
    SCAN --> PARSER
    SCAN --> REG
    AF --> REG
    REG --> A1 & A2 & A3 & AN
    A1 & A2 & A3 & AN -->|CodeSmell list| CAT
    CAT -->|enriched CodeSmell| GUI
    SCAN --> PATHS
    AF --> PATHS
```

### Scan pipeline (per project)

```mermaid
sequenceDiagram
    participant User
    participant GUI as gui.py
    participant Scan as scan_directory()
    participant Reg as SmellRegistry
    participant An as Analyzers
    participant Cat as enrich_smell()
    participant Fin as finalize()

    User->>GUI: Select folder + Scan
    GUI->>Scan: background thread
    Scan->>Reg: reset_all()
    loop each .py file
        Scan->>Scan: parse_file() → AST + source
        Scan->>Reg: run_file_analysis(path, tree, content)
        Reg->>An: analyze() on each registered analyzer
        An-->>Reg: raw CodeSmell[]
        Reg->>Cat: enrich each smell
        Cat-->>Reg: suggestion text attached
    end
    Scan->>Reg: finalize_analysis()
    Reg->>Fin: finalize() on cross-file analyzers
    Fin-->>Scan: global smells (Data Clump, Duplicate Code, …)
    Scan-->>GUI: full smell list
    GUI->>User: tree view + quality gate
```

### Two-phase analysis

| Phase | When | Used by |
|-------|------|---------|
| **Per-file `analyze()`** | Immediately after each file is parsed | Most smells (naming, long method, feature envy, …) |
| **Cross-file `finalize()`** | After all files in the scan have been processed | Data Clumps, Duplicate Code, Shotgun Surgery, Speculative Generality (abstract-class check) |

Analyzers that need project-wide state implement `reset()` to clear collections at the start of each scan.

### Registry pattern

`main.py` builds a single `SmellRegistry` and registers every analyzer. The registry never knows detection rules—it only:

1. Iterates registered analyzers for each file.
2. Catches per-analyzer errors so one failure does not stop the scan.
3. Calls `enrich_smell()` on every finding before returning it.

Adding a smell = new `BaseSmellAnalyzer` subclass + `registry.register(...)` + catalog entry in `smell_catalog.py`.

---

## Project layout

```text
Smell_Detector/
├── main.py                      # Entry: build_registry(), launch GUI
├── gui.py                       # Tkinter UI, editor, re-check, auto-fix trigger
│
├── analyzer/                    # All smell detectors
│   ├── base_analyzer.py         # CodeSmell + BaseSmellAnalyzer
│   ├── smell_registry.py        # Runs analyze() / finalize() on all plugins
│   ├── smell_catalog.py         # Refactoring suggestions per smell type
│   ├── quality_smells.py        # Naming, Comments, Dead Code, Duplicate, …
│   ├── class_smells.py          # Large/God/Lazy/Data class, Refused Bequest, …
│   ├── feature_envy.py
│   ├── complex_method.py        # Cyclomatic complexity
│   ├── data_clumps.py
│   ├── long_method.py
│   ├── long_parameter_list.py
│   ├── empty_except.py
│   └── style_smells.py          # Whitespace / blank lines / final newline
│
├── utils/
│   ├── parser.py                # read file + ast.parse()
│   ├── analysis.py              # scan_directory(), analyze_file()
│   └── paths.py                 # normalize_path()
│
├── sample_project/              # Demo code with intentional smells
├── requirements.txt
└── README.md
```

---

## Core data model

### `CodeSmell` (`analyzer/base_analyzer.py`)

Each finding is a `CodeSmell` object:

| Field | Meaning |
|-------|---------|
| `file_path` | Absolute, normalized path to the `.py` file |
| `smell_type` | Canonical name (e.g. `"Long Method"`) |
| `scope` | Function, class, or region (e.g. `"process_order()"`) |
| `line_number` | Starting line for UI highlight |
| `description` | Human-readable detail |
| `severity` | `"Low"`, `"Medium"`, or `"High"` |
| `suggestion` | Refactoring advice (always filled from `SMELL_CATALOG` when a match exists) |

### `enrich_smell()` (`analyzer/smell_catalog.py`)

Every smell passes through enrichment before the GUI sees it:

1. Look up `smell_type` in `SMELL_CATALOG`.
2. If a catalog entry exists, set `suggestion` to that text (ensures the UI always shows guidance).
3. Otherwise use a generic fallback message.

---

## Detection logic (every smell)

> **Full reference:** See [CODE_SMELL_DETECTION.md](CODE_SMELL_DETECTION.md) for step-by-step detection logic, thresholds, severity rules, and which module implements each smell.

### Python (AST-based)

Python detectors use the **`ast`** module. Thresholds below are the current defaults in code.

### Other languages (heuristic)

Non-Python files are scanned with line- and pattern-based rules in `analyzer/generic_smells.py` (long lines/files/methods, deep nesting, magic numbers, TODOs, empty catch blocks, duplicate blocks, plus style checks shared with Python). Supported extensions are listed in `utils/languages.py`; unknown `.<name>` source extensions fall back to the generic profile.

| Smell | Generic approach |
|-------|------------------|
| Long Line | Character count per line |
| Long File | Total line count |
| Long Method | Function signature heuristics + line span |
| Long Parameter List | Commas in signature parentheses |
| Deep Nesting | Braces + indentation depth |
| Magic Number | Numeric literal regex |
| Comments | TODO/FIXME and commented-out code patterns |
| Empty Except | `catch {}`, empty `except:` patterns |
| Duplicate Code | Normalized line-block hashing (`finalize`) |
| Style | Trailing whitespace, blank lines, final newline |

Heuristic checks are less precise than Python AST rules but work across languages without extra dependencies.

### Class & hierarchy smells — `class_smells.py`

| Smell | Logic | Flag rule |
|-------|--------|-----------|
| **Large Class** | Count methods on `ast.ClassDef` + unique class-level and `self.` attributes | Methods > **10** OR attributes > **8** |
| **God Class** | Same counts, stricter tier | Methods > **18** OR attributes > **15** (reported instead of Large Class when exceeded) |
| **Lazy Class** | Data-heavy, behavior-light | ≤ **1** method and ≥ **4** attributes |
| **Data Class** | Fields without behavior | ≥ **3** attributes and no methods beyond `__init__` / `__repr__` / `__str__` |
| **Divergent Change** | Many unrelated method “families” in one class | ≥ **6** methods and ≥ **5** distinct name prefixes (`get_`, `save_`, `calc_`, …) |
| **Refused Bequest** | Override that ignores parent contract | Method name looks like override (`set_`, `update_`, `handle_`, …) and body is only `pass`, `...`, or `raise NotImplementedError` |

### Code quality smells — `quality_smells.py`

| Smell | Logic | Flag rule |
|-------|--------|-----------|
| **Inappropriate Naming** | AST name nodes + `snake_case` regex | Single-letter names (except `i,j,k,n,x,y,z,_`); non–snake_case function/class names |
| **Comments** | Line scan of source text | Line looks like commented-out code (`# if`, `# def`, …) or bare `# TODO` |
| **Dead Code** | Def/use analysis + control flow | Unused top-level defs; code after `return`; unused imports; function body that is only `pass` |
| **Duplicate Code** | `finalize()`: hash normalized `ast.unparse(body)` | Same body hash in ≥ **2** functions, body length ≥ **40** chars normalized |
| **Primitive Obsession** | Parameter types + literal scan in function | ≥ **4** primitive parameters OR ≥ **3** magic numbers (not 0/1/-1) in one function |
| **Switch Statements** | `if/elif` chains and `match` | ≥ **4** linked `if/elif` nodes OR `match` with ≥ **4** cases |
| **Middle Man** | Method body shape | Single `return other_obj.method(...)` where `other_obj` is not `self` |
| **Speculative Generality** | Per-file + `finalize()` | Unused extra parameters; abstract-style base class appearing in only one file |
| **Oddball Solution** | Compare methods inside a class | One method uses `match` or long `if/elif` chain while siblings do not |
| **Contrived Complexity** | Nesting depth in function | Nesting depth ≥ **4** OR ≥ **2** nested inner functions |
| **Shotgun Surgery** | `finalize()`: small functions across files | Same short function name in ≥ **4** files and ≥ **5** sites (excludes `_` names and `main`) |

### Dedicated module analyzers

| Smell | Module | Logic | Flag rule |
|-------|--------|--------|-----------|
| **Feature Envy** | `feature_envy.py` | In class methods, count `self.` vs `other.` attribute accesses | For some `other`, `other_count > self_count` and `other_count ≥ **3**` |
| **Data Clump** | `data_clumps.py` | `finalize()`: parameter combinations across all functions | Same group of ≥ **3** parameter names appears in ≥ **2** functions; subset deduplication applied |
| **Long Method** | `long_method.py` | Line span from `lineno` to `end_lineno` | Function body > **40** lines (High if > **80**) |
| **Long Parameter List** | `long_parameter_list.py` | Count `ast.arguments` (exclude `self`/`cls`) | > **5** parameters (High if > **8**) |
| **Complex Method** | `complex_method.py` | Cyclomatic complexity visitor on function body | Complexity > **10** (`if`, loops, `except`, `and`/`or` branches); High if > **15–20** |
| **Empty Except** | `empty_except.py` | `try/except` handlers | Bare `except:` or handler with only `pass` / empty body |

### Style smells — `style_smells.py`

| Smell | Logic | Flag rule |
|-------|--------|-----------|
| **Trailing Whitespace** | Compare `line.rstrip()` vs raw line | Any line with trailing spaces/tabs |
| **Extra Blank Lines** | Scan consecutive blank lines | More than **2** blank lines in a row |
| **Missing Final Newline** | End of file check | File does not end with `\n` |

### Errors (orchestration, not analyzers)

| Smell | Source |
|-------|--------|
| **Syntax Error** | `ast.parse()` failed for a file |
| **File Access Error** | File missing or unreadable |

---

## GUI workflow and severity colors

```mermaid
flowchart LR
    A[Browse folder] --> B[Scan]
    B --> C[Findings tree]
    C --> D[Select smell]
    D --> E[Editor loads file\nhighlight line]
    D --> F[Description + suggestion]
    E --> G{User edits?}
    G -->|Save| H[Write to disk]
    H --> I[Re-check file]
    I --> J{Smell still at\nsame line/type?}
    J -->|No| K[Show Resolved]
    J -->|Yes| L[Still listed]
```

### Severity highlighting (findings + editor)

| Severity | Meaning | Color |
|----------|---------|--------|
| **High** | Large impact | Maroon |
| **Medium** | Moderate impact | Light orange (bright enough to read on dark rows) |
| **Low** | Smaller impact | Steel blue |

**Green** is reserved for the **quality gate** when the project scan reports no smells (`All clear`), and for the **Resolved** badge after a successful re-check — not for low-severity findings.

- **Scan** runs in a **background thread**; the UI polls a queue so the window stays responsive.
- **Suggested fix** shows catalog text for the selected smell in a dedicated panel.
- **Re-check file** re-runs all per-file analyzers on the saved buffer (not a full project rescan).
- For cross-file smells (Data Clump, Duplicate Code, Shotgun Surgery), run a full **Scan** again after widespread edits.

---

## How to run

### Requirements

- **Python 3.8+**
- **Tkinter** (included with most Windows/macOS Python installs; on Debian/Ubuntu: `sudo apt install python3-tk`)

No third-party packages are required.

```bash
pip install -r requirements.txt
```

### Start the application

```bash
python main.py
```

### Quick test scan

1. Click **Browse** and select the `sample_project` folder in this repository.
2. Click **Scan**.
3. Click a row in the findings list — the file opens in the editor with the smelly line highlighted.
4. Read **Suggested fix** in the panel below the description.
5. Optionally edit code → **Save** → **Re-check file** to see if the smell cleared.

---

## Extending the tool

1. Create a class inheriting `BaseSmellAnalyzer` in `analyzer/`.
2. Implement `analyze(file_path, tree, content) -> List[CodeSmell]`.
3. If the smell needs cross-file data, store state in `analyze()`, return `[]`, and implement `finalize()`.
4. Add an entry to `SMELL_CATALOG` in `analyzer/smell_catalog.py` with a `suggestion` string.
5. Register the analyzer in `build_registry()` inside `main.py`.

The registry and GUI will pick up new smells automatically on the next scan.
"# Code-Smells" 
"# Code-Smells" 
