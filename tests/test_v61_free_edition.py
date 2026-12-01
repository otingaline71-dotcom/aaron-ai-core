# -*- coding: utf-8 -*-
"""Smoke tests for the free edition (no GUI required)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from aaron_ai.core.free_llm_router import DEFAULT_FREE_LLM_CATALOG, get_free_router
from aaron_ai.core.neural_graft import NEURON_COUNT, get_neural_graft
from aaron_ai.core.native_bridge import native_core
from aaron_ai.core.vector_memory import VectorMemorySystem
from aaron_ai.services.installer import build_vortex_plan, execute_plan
from aaron_ai.services.system_probe import detect_system, profile_from_choice


class FreeEditionTests(unittest.TestCase):
    def test_free_pool_catalog(self):
        router = get_free_router()
        self.assertGreaterEqual(len(DEFAULT_FREE_LLM_CATALOG), 20)
        self.assertTrue(router.state_file.parent.is_dir())
        self.assertTrue(router.get_active_summary())

    def test_neural_graft_50_neurons(self):
        with tempfile.TemporaryDirectory() as tmp:
            graft = get_neural_graft(Path(tmp))
            status = graft.activate("qwen-test.gguf", "Qwen Test")
            self.assertEqual(status.neuron_count, NEURON_COUNT)
            pack = Path(status.pack_path)
            self.assertTrue(pack.is_file())
            self.assertIn("NEURON_COUNT = 50", pack.read_text(encoding="utf-8"))
            system, report = graft.enhance("qwen-test.gguf", "Всегда отвечай кратко", "system")
            self.assertIn("50 neurons", report)
            graft.observe("qwen-test.gguf", "Отвечай кратко и по делу", "ok")
            _, report2 = graft.enhance("qwen-test.gguf", "Отвечай кратко и по делу", "system")
            self.assertIn("memories", report2)

    def test_installer_plans_all_systems(self):
        for profile in (
            detect_system(),
            profile_from_choice("windows", "Windows 7"),
            profile_from_choice("linux", "Linux 5"),
            profile_from_choice("macos", "10.13"),
        ):
            plan = build_vortex_plan(profile=profile, use_ai=False)
            self.assertTrue(plan.steps)
            self.assertIn("VortexCode", plan.describe())
            result = execute_plan(plan, dry_run=True)
            self.assertTrue(result.success, result.error)

    def test_vector_memory_and_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            vm = VectorMemorySystem(Path(tmp) / "vector.db")
            vm.add_memory("Тест", "Локальная векторная память и бесплатные API", "test", "a,b")
            matches = vm.search_relevant("векторная память API", 3)
            self.assertIsInstance(matches, list)
            graph = vm.build_graph()
            self.assertIn("nodes", graph)
            vm.close()
        # Native bridge must never crash even if the shared library is absent.
        self.assertIsInstance(native_core.available, bool)


if __name__ == "__main__":
    unittest.main()
