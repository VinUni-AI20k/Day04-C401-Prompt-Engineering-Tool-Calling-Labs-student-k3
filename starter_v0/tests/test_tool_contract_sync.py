from __future__ import annotations

import inspect
import re
import unittest
from pathlib import Path

from tools import TOOL_FUNCTIONS, load_tool_declarations


ROOT = Path(__file__).resolve().parents[1]


class ToolContractSyncTests(unittest.TestCase):
    def test_yaml_registry_folders_and_signatures_are_synchronized(self) -> None:
        declarations = load_tool_declarations(ROOT / "artifacts" / "tools.yaml")
        declared_names = [declaration["name"] for declaration in declarations]

        self.assertEqual(len(declared_names), len(set(declared_names)))
        self.assertEqual(set(declared_names), set(TOOL_FUNCTIONS))

        for declaration in declarations:
            tool_name = declaration["name"]
            tool_dir = ROOT / "tools" / tool_name
            tool_doc = tool_dir / "TOOL.md"
            tool_code = tool_dir / "tool.py"

            self.assertTrue(tool_doc.is_file(), f"Missing {tool_doc}")
            self.assertTrue(tool_code.is_file(), f"Missing {tool_code}")

            frontmatter = tool_doc.read_text(encoding="utf-8")
            match = re.search(r"(?m)^name:\s*(\S+)\s*$", frontmatter)
            self.assertIsNotNone(match, f"Missing name frontmatter in {tool_doc}")
            self.assertEqual(match.group(1), tool_name)

            schema = declaration.get("parameters", {})
            schema_args = set((schema.get("properties") or {}).keys())
            function_args = set(
                inspect.signature(TOOL_FUNCTIONS[tool_name]).parameters
            )
            self.assertEqual(
                schema_args,
                function_args,
                f"Argument mismatch for {tool_name}",
            )


if __name__ == "__main__":
    unittest.main()
