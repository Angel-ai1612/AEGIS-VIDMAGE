"""Run with python -m unittest discover -s tests -v."""
import ast
import contextlib
import io
from pathlib import Path
from types import SimpleNamespace
import unittest


class StartupLoggingTests(unittest.TestCase):
    def startup_output(self, key):
        source = Path(__file__).resolve().parents[1] / "app" / "main.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        # Execute only key lookup and top-level print statements, without starting
        # the API, loading .env files or connecting to external services.
        statements = [node for node in tree.body if
            (isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "bitmind_key" for t in node.targets))
            or (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name) and node.value.func.id == "print")]
        output = io.StringIO()
        namespace = {"os": SimpleNamespace(getenv=lambda name: key)}
        with contextlib.redirect_stdout(output):
            exec(compile(ast.Module(body=statements, type_ignores=[]), str(source), "exec"), namespace)
        return output.getvalue()

    def test_configured_key_is_not_disclosed(self):
        key = "sentinel-secret-for-startup-test"
        output = self.startup_output(key)
        self.assertIn("YES", output)
        self.assertNotIn(key, output)
        self.assertNotIn(key[:10], output)

    def test_missing_key_reports_status(self):
        self.assertIn("NO", self.startup_output(None))


if __name__ == "__main__":
    unittest.main()
