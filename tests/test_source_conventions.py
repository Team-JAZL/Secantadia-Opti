# Enforce one-line comments exclusively at file and function headers.
import ast
import io
from pathlib import Path
import tokenize
import unittest


ROOT = Path(__file__).resolve().parents[1]
PYTHON_FILES = (ROOT / "main.py", *sorted((ROOT / "app").rglob("*.py")),
                *sorted((ROOT / "methods").rglob("*.py")), *sorted((ROOT / "tests").rglob("*.py")))


class SourceConventionTests(unittest.TestCase):
    # Require a one-line purpose comment before any program or stylesheet content.
    def test_program_files_start_with_purpose_comments(self):
        for path in PYTHON_FILES:
            with self.subTest(path=path.relative_to(ROOT)):
                self.assertTrue(path.read_text(encoding="utf-8").startswith("# "))
        for suffix, prefix, ending in (("js", "// ", ""), ("css", "/* ", " */"), ("html", "<!-- ", " -->")):
            for path in (ROOT / "app").rglob(f"*.{suffix}"):
                with self.subTest(path=path.relative_to(ROOT)):
                    first_line = path.read_text(encoding="utf-8").splitlines()[0]
                    self.assertTrue(first_line.startswith(prefix))
                    self.assertTrue(first_line.endswith(ending))

    # Allow standalone comments only at file and function header positions.
    def test_python_comments_are_only_headers(self):
        for path in PYTHON_FILES:
            source = path.read_text(encoding="utf-8")
            allowed_lines = {1}
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    line = min([node.lineno, *(item.lineno for item in node.decorator_list)])
                    allowed_lines.add(line - 1)
                elif isinstance(node, ast.Lambda):
                    allowed_lines.add(node.lineno - 1)
            for token in tokenize.generate_tokens(io.StringIO(source).readline):
                if token.type == tokenize.COMMENT:
                    with self.subTest(path=path.relative_to(ROOT), line=token.start[0]):
                        self.assertFalse(token.line[:token.start[1]].strip())
                        self.assertIn(token.start[0], allowed_lines)

    # Require one-line headers for decorated, nested and anonymous functions.
    def test_python_definitions_have_preceding_comments(self):
        for path in PYTHON_FILES:
            source = path.read_text(encoding="utf-8")
            lines = source.splitlines()
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    line = min([node.lineno, *(item.lineno for item in node.decorator_list)])
                elif isinstance(node, ast.Lambda):
                    line = node.lineno
                else:
                    continue
                with self.subTest(path=path.relative_to(ROOT), line=line):
                    self.assertGreater(line, 1)
                    self.assertTrue(lines[line-2].lstrip().startswith("# "))

    # Reject standalone documentation strings while preserving strings used as program data.
    def test_python_has_no_standalone_documentation_strings(self):
        for path in PYTHON_FILES:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                    with self.subTest(path=path.relative_to(ROOT), line=node.lineno):
                        self.assertNotIsInstance(node.value.value, str)


if __name__ == "__main__":
    unittest.main()
