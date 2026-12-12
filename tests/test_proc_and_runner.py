# -*- coding: utf-8 -*-
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CORE_DIR = Path(__file__).resolve().parent.parent / "core"
sys.path.insert(0, str(CORE_DIR))

from proc_utils import resolve_python_executable, run_command_safe
from audit_sca import generate_cyclonedx_sbom


class TestProcAndRunner(unittest.TestCase):
    def test_timeout_terminates_process_cleanly(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            run_command_safe(
                [sys.executable, "-c", "import time; time.sleep(10)"],
                cwd=str(CORE_DIR),
                timeout=1,
            )

    def test_resolve_python_prefers_local_venv(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            if sys.platform == "win32":
                py_path = root / ".venv" / "Scripts" / "python.exe"
            else:
                py_path = root / ".venv" / "bin" / "python"
            py_path.parent.mkdir(parents=True, exist_ok=True)
            py_path.write_text("stub", encoding="utf-8")

            resolved = resolve_python_executable(root)
            self.assertEqual(Path(resolved), py_path)

    def test_generate_sbom_is_idempotent_when_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(
                json.dumps({"name": "demo", "dependencies": {"zod": "^3.23.0"}}),
                encoding="utf-8",
            )
            ok1, count1, _ = generate_cyclonedx_sbom(root)
            self.assertTrue(ok1)
            self.assertEqual(count1, 1)
            sbom_file = root / "sbom.cdx.json"
            first_raw = sbom_file.read_text(encoding="utf-8")

            ok2, count2, _ = generate_cyclonedx_sbom(root)
            self.assertTrue(ok2)
            self.assertEqual(count2, 1)
            second_raw = sbom_file.read_text(encoding="utf-8")
            self.assertEqual(first_raw, second_raw)


if __name__ == "__main__":
    unittest.main()
