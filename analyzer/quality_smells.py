import ast
import hashlib
import re
from collections import defaultdict
from typing import Dict, List, Set, Tuple

from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell

ALLOWED_NUMS = {0, 1, -1, 0.0, 1.0, -1.0}
SNAKE = re.compile(r"^[a-z_][a-z0-9_]*$")


# --- Naming ---

class NamingSmellAnalyzer(BaseSmellAnalyzer):
    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        allowed_short = frozenset("ijknxyz_")
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                if len(node.id) <= 1 and node.id not in allowed_short:
                    smells.append(CodeSmell(file_path, "Inappropriate Naming", node.id, node.lineno or 1,
                        f"Name '{node.id}' is too short to be meaningful.", "Low"))
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if not SNAKE.match(node.name) and not node.name.startswith("__"):
                    smells.append(CodeSmell(file_path, "Inappropriate Naming", node.name, node.lineno,
                        f"'{node.name}' should use snake_case for functions/classes in Python.", "Low"))
            if isinstance(node, ast.arg) and node.arg not in ("self", "cls") and len(node.arg) <= 1:
                smells.append(CodeSmell(file_path, "Inappropriate Naming", node.arg, node.lineno or 1,
                    f"Parameter '{node.arg}' is not descriptive.", "Low"))
        return smells


# --- Comments ---

class CommentSmellAnalyzer(BaseSmellAnalyzer):
    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for i, line in enumerate(content.splitlines(), 1):
            stripped = line.strip()
            if re.match(r"^#\s*(if|for|while|def|class|return|import)\b", stripped):
                smells.append(CodeSmell(file_path, "Comments", "commented-code", i,
                    "Commented-out code should be removed; use version control instead.", "Medium"))
            if re.match(r"^#\s*TODO\b", stripped, re.I) and "FIXME" not in stripped.upper():
                smells.append(CodeSmell(file_path, "Comments", "todo", i,
                    "TODO comment without owner or ticket — resolve or track it.", "Low"))
        return smells


# --- Dead code ---

class _DefUseVisitor(ast.NodeVisitor):
    def __init__(self):
        self.defined: Dict[str, int] = {}
        self.used: Set[str] = set()

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self.defined[node.name] = node.lineno
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        self.defined[node.name] = node.lineno
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        self.defined[node.name] = node.lineno
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name):
        if isinstance(node.ctx, ast.Load):
            self.used.add(node.id)
        self.generic_visit(node)


class DeadCodeSmellAnalyzer(BaseSmellAnalyzer):
    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        du = _DefUseVisitor()
        du.visit(tree)
        for name, lineno in du.defined.items():
            if name.startswith("_"):
                continue
            if name not in du.used:
                smells.append(CodeSmell(file_path, "Dead Code", name, lineno,
                    f"'{name}' is defined but never used in this module.", "Medium",
                    ))

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                    smells.append(CodeSmell(file_path, "Dead Code", f"{node.name}()", node.lineno,
                        f"Function '{node.name}' only contains pass.", "Low",
                        ))

        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            seen_return = False
            for stmt in node.body:
                if seen_return:
                    smells.append(CodeSmell(file_path, "Dead Code", f"{node.name}()", stmt.lineno,
                        "Code after return is unreachable.", "Medium"))
                    break
                if isinstance(stmt, ast.Return):
                    seen_return = True

        from analyzer.unused_import import _ImportCollector, _NameUsageCollector
        imports = _ImportCollector()
        imports.visit(tree)
        usage = _NameUsageCollector()
        usage.visit(tree)
        seen_lines: Set[int] = set()
        for name, lineno, _ in imports.imports:
            if name in usage.used or lineno in seen_lines:
                continue
            seen_lines.add(lineno)
            smells.append(CodeSmell(file_path, "Dead Code", name, lineno,
                f"Unused import '{name}'.", "Low"))
        return smells


# --- Duplicate code (cross-file finalize) ---

class DuplicateCodeAnalyzer(BaseSmellAnalyzer):
    def __init__(self):
        self.bodies: Dict[str, List[Tuple[str, str, int]]] = defaultdict(list)

    def reset(self):
        self.bodies.clear()

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and len(node.body) >= 2:
                try:
                    src = ast.unparse(node.body)
                except Exception:
                    continue
                norm = re.sub(r"\s+", "", src)
                if len(norm) < 40:
                    continue
                key = hashlib.md5(norm.encode()).hexdigest()
                self.bodies[key].append((file_path, node.name, node.lineno))
        return []

    def finalize(self) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for _key, locs in self.bodies.items():
            if len(locs) < 2:
                continue
            names = ", ".join(f"{n}() @ {p}" for p, n, _ in locs[:4])
            for file_path, name, lineno in locs:
                smells.append(CodeSmell(file_path, "Duplicate Code", f"{name}()", lineno,
                    f"Similar implementation appears in {len(locs)} places: {names}.", "High"))
        return smells


# --- Primitive obsession ---

class PrimitiveObsessionAnalyzer(BaseSmellAnalyzer):
    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                params = [a for a in node.args.args if a.arg not in ("self", "cls")]
                primitives = sum(
                    1 for a in params
                    if a.annotation is None or (
                        isinstance(a.annotation, ast.Name) and a.annotation.id in ("int", "str", "float", "bool")
                    )
                )
                if primitives >= 4:
                    smells.append(CodeSmell(file_path, "Primitive Obsession", f"{node.name}()", node.lineno,
                        f"'{node.name}' takes {primitives} primitive parameters — consider a value object.", "Medium"))
                magic = 0
                for child in ast.walk(node):
                    if isinstance(child, ast.Constant) and isinstance(child.value, (int, float)) and child.value not in ALLOWED_NUMS:
                        magic += 1
                if magic >= 3:
                    smells.append(CodeSmell(file_path, "Primitive Obsession", f"{node.name}()", node.lineno,
                        f"'{node.name}' uses {magic} unexplained numeric literals.", "Low"))
        return smells


# --- Switch statements ---

def _elif_chain(node: ast.If) -> list:
    chain = [node]
    current = node
    while current.orelse and len(current.orelse) == 1 and isinstance(current.orelse[0], ast.If):
        current = current.orelse[0]
        chain.append(current)
    return chain


class SwitchStatementAnalyzer(BaseSmellAnalyzer):
    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.If):
                chain = _elif_chain(node)
                if len(chain) >= 4:
                    smells.append(CodeSmell(file_path, "Switch Statements", "if/elif chain", node.lineno,
                        f"Long if/elif chain ({len(chain)} branches). Prefer dict dispatch, match/case, or polymorphism.", "Medium"))
            if isinstance(node, ast.Match) and len(node.cases) >= 4:
                smells.append(CodeSmell(file_path, "Switch Statements", "match", node.lineno,
                    f"Large match with {len(node.cases)} cases — consider strategy objects.", "Medium"))
        return smells


# --- Middle man ---

class MiddleManAnalyzer(BaseSmellAnalyzer):
    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if len(node.body) != 1:
                continue
            stmt = node.body[0]
            if isinstance(stmt, ast.Return) and isinstance(stmt.value, ast.Call):
                call = stmt.value
                if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name) and call.func.value.id != "self":
                    smells.append(CodeSmell(file_path, "Middle Man", f"{node.name}()", node.lineno,
                        f"'{node.name}' only delegates to '{call.func.value.id}' — client may call it directly.", "Medium"))
        return smells


# --- Speculative generality ---

class SpeculativeGeneralityAnalyzer(BaseSmellAnalyzer):
    def __init__(self):
        self.classes: Dict[str, List[str]] = defaultdict(list)

    def reset(self):
        self.classes.clear()

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                bases = [ast.unparse(b) for b in node.bases]
                if any("ABC" in b or "abstract" in b.lower() for b in bases):
                    self.classes[node.name].append(file_path)
                for m in node.body:
                    if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if any(a.arg in ("*args", "kwargs") or a.arg.startswith("*") for a in m.args.args + m.args.kwonlyargs):
                            pass
                        unused = [a for a in m.args.args if a.arg not in ("self", "cls")]
                        if len(unused) >= 2 and len(m.body) <= 2:
                            smells.append(CodeSmell(file_path, "Speculative Generality", f"{node.name}.{m.name}()", m.lineno,
                                f"Method '{m.name}' declares unused parameters for hypothetical future use.", "Low"))
        return smells

    def finalize(self) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for cls, paths in self.classes.items():
            if len(paths) == 1:
                smells.append(CodeSmell(paths[0], "Speculative Generality", cls, 1,
                    f"Abstract-style class '{cls}' appears only once — YAGNI may apply.", "Low"))
        return smells


# --- Oddball solution ---

class OddballSolutionAnalyzer(BaseSmellAnalyzer):
    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            methods = [m for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
            if len(methods) < 3:
                continue
            flags = []
            for m in methods:
                has_match = any(isinstance(n, ast.Match) for n in ast.walk(m))
                long_if = any(isinstance(n, ast.If) and len(_elif_chain(n)) >= 4 for n in ast.walk(m))
                flags.append(has_match or long_if)
            if any(flags) and not all(flags):
                for m, flag in zip(methods, flags):
                    if flag:
                        smells.append(CodeSmell(file_path, "Oddball Solution", f"{node.name}.{m.name}()", m.lineno,
                            f"Method '{m.name}' solves problems differently than sibling methods in '{node.name}'.", "Low"))
                        break
        return smells


# --- Contrived complexity ---

class ContrivedComplexityAnalyzer(BaseSmellAnalyzer):
    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            depth = self._max_depth(node, 0)
            nested_funcs = sum(1 for n in ast.walk(node) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n is not node)
            if depth >= 4 or nested_funcs >= 2:
                smells.append(CodeSmell(file_path, "Contrived Complexity", f"{node.name}()", node.lineno,
                    f"'{node.name}' has nesting depth {depth} and {nested_funcs} nested functions — simplify control flow.", "Medium"))
        return smells

    def _max_depth(self, node: ast.AST, depth: int) -> int:
        best = depth
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.If, ast.For, ast.While, ast.With, ast.Try)):
                best = max(best, self._max_depth(child, depth + 1))
            elif not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                best = max(best, self._max_depth(child, depth))
        return best


# --- Shotgun surgery (cross-file) ---

class ShotgunSurgeryAnalyzer(BaseSmellAnalyzer):
    def __init__(self):
        self.func_sites: Dict[str, List[Tuple[str, int]]] = defaultdict(list)

    def reset(self):
        self.func_sites.clear()

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and len(node.body) <= 3:
                self.func_sites[node.name].append((file_path, node.lineno))
        return []

    def finalize(self) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for name, sites in self.func_sites.items():
            if name.startswith("_") or name in ("main", "__init__"):
                continue
            files = {p for p, _ in sites}
            if len(files) >= 4 and len(sites) >= 5:
                for file_path, lineno in sites[:6]:
                    smells.append(CodeSmell(file_path, "Shotgun Surgery", f"{name}()", lineno,
                        f"Small '{name}' appears in {len(files)} files — one change may require edits everywhere.", "High"))
        return smells
