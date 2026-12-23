"""Regression tests for the installed application's Gemini-only setup."""
import ast
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from memory import config_manager as cm
from core import gemini

ROOT = Path(__file__).resolve().parents[1]

class GeminiOnlyTests(unittest.TestCase):
    def test_legacy_config_and_atomic_setup(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "api_keys.json"
            cfg.write_text(json.dumps({"local_only": True, "assistant_name": "PAX",
                "providers": {"mode": "pipeline", "coding": "old", "sidecar": "old",
                              "creds": {"old": {"api_key": "synthetic"}}}}))
            with patch.object(cm, "CONFIG_FILE", cfg), patch.object(cm, "CONFIG_DIR", Path(d)):
                self.assertEqual(cm.get_provider_mode(), "gemini")
                self.assertEqual(cm.get_coding_provider(), "")
                self.assertEqual(cm.get_sidecar_provider(), "")
                cm.save_provider_mode("pipeline")
                self.assertEqual(cm.get_providers()["mode"], "gemini")
                cm.save_gemini_setup(" dummy ", True, "windows")
                self.assertTrue(cm.gemini_request_allowed("dummy"))
                actual = cm.load_api_keys()
                self.assertNotIn("local_only", actual)
                self.assertEqual(actual["assistant_name"], "PAX")
                self.assertEqual(actual["os_system"], "windows")
                self.assertIn("old", actual["providers"]["creds"])
                cm.save_gemini_setup("new", False)
                self.assertFalse(cm.gemini_request_allowed("new"))
                self.assertFalse(cm.gemini_request_allowed("dummy"))
                with self.assertRaises(ValueError):
                    cm.save_gemini_setup("", True)

    def test_free_tier_key_save_single_action(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / "api_keys.json"
            with patch.object(cm, "CONFIG_FILE", cfg), patch.object(cm, "CONFIG_DIR", Path(d)):
                cm.save_gemini_setup("old", False)
                self.assertFalse(cm.gemini_request_allowed("old"))
                cm.save_free_tier_gemini_key("old")
                self.assertTrue(cm.gemini_request_allowed("old"))
                cm.save_free_tier_gemini_key("new", "windows")
                self.assertTrue(cm.gemini_request_allowed("new"))
                self.assertFalse(cm.gemini_request_allowed("old"))
                cm.save_api_keys("different")
                self.assertFalse(cm.gemini_request_allowed("different"))

    def test_no_separate_checkbox_in_gemini_forms(self):
        panel = (ROOT / "gui/providers_panel.py").read_text()
        self.assertNotIn("QCheckBox", panel)
        self.assertIn("save_free_tier_gemini_key(self._key.text())", panel)
        setup = (ROOT / "gui/overlays.py").read_text().split("class HueWheel")[0]
        self.assertNotIn("self._free_confirm", setup)
        self.assertIn("self.done.emit(key, self._sel_os)", setup)

    def test_gemini_key_file_shared_with_installer_config(self):
        self.assertEqual(gemini._KEY_FILE, cm.CONFIG_FILE)

    def test_new_live_model_and_model_only_fallback(self):
        self.assertEqual(gemini.LIVE_MODELS[0], "models/gemini-4-live")
        self.assertTrue(all("live" in name for name in gemini.LIVE_MODELS))
        with patch.object(gemini, "_cooling", side_effect=lambda m: m == gemini.LIVE_MODELS[0]):
            self.assertEqual(gemini.live_model(), gemini.LIVE_MODELS[1])
        self.assertFalse(gemini.note_live_failure(gemini.LIVE_MODELS[0], "API key not valid; permission denied"))

    def test_explicit_legacy_provider_cannot_be_called(self):
        with patch.object(gemini, "api_key", return_value="dummy"), \
             patch.object(cm, "gemini_request_allowed", return_value=True), \
             patch.object(gemini, "_live_call", return_value=Mock(text="ok")) as live, \
             patch.object(gemini, "_provider_call") as external:
            reply = gemini.call("hello", provider="ollama@local")
            self.assertEqual(reply.text, "ok")
            live.assert_called_once()
            external.assert_not_called()

    def test_setup_and_session_do_not_offer_pipeline(self):
        source = (ROOT / "gui/overlays.py").read_text()
        self.assertNotIn("NO KEY — USE A LOCAL MODEL", source)
        panel = (ROOT / "gui/providers_panel.py").read_text()
        self.assertNotIn("MY OWN SETUP", panel)
        tree = ast.parse((ROOT / "main.py").read_text())
        session = next(n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == "_open_session")
        self.assertNotIn("PipelineEngine", ast.unparse(session))
        self.assertIn("v1beta", ast.unparse(session))

if __name__ == "__main__":
    unittest.main()
