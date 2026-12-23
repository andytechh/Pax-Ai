"""Offline regression tests at the actual task and provider entry points."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core import gemini
from core.tasks import brain
from core.free_ai_policy import FREE_ENDPOINTS, require_provider_config
from memory import config_manager as cm
from providers import registry
from providers.llm_openai import CATALOG


ROUTER = 'openai_compat@openrouter_free'
ZEN = 'openai_compat@opencode_zen_free'
GOOD = {'base_url': FREE_ENDPOINTS[ROUTER], 'model': 'openrouter/free', 'api_key': 'synthetic'}


class ProviderRuntimeTests(unittest.TestCase):
    def test_build_blocks_before_factory_or_cache_lookup(self):
        with patch.object(registry, '_build') as factory:
            for pid, cfg in [(ROUTER, dict(GOOD, base_url='https://example.invalid/v1')),
                             (ROUTER, dict(GOOD, model='paid-model')),
                             ('openai_compat@openai', GOOD), ('tts_elevenlabs', {})]:
                with self.subTest(pid=pid, cfg=cfg), self.assertRaises(RuntimeError):
                    registry.build(pid, cfg)
            factory.assert_not_called()
            registry.build(ROUTER, GOOD)
            factory.assert_called_once_with(ROUTER, GOOD)

    def test_catalog_listing_filters_without_generating(self):
        model = Mock()
        model.models.return_value = ['openrouter/free', 'vendor/model:free', 'paid-model']
        with patch.object(registry, '_build', return_value=model) as factory:
            items, kind = registry.list_options(ROUTER, dict(GOOD, model=''))
            self.assertEqual(kind, 'model')
            self.assertEqual(items, [('openrouter/free', 'openrouter/free'), ('vendor/model:free', 'vendor/model:free')])
            model.complete.assert_not_called()
            with self.assertRaises(RuntimeError):
                registry.list_options(ROUTER, dict(GOOD, base_url='https://openrouter.ai.example.invalid/api/v1'))
            self.assertEqual(factory.call_count, 1)

    def test_endpoint_and_presets(self):
        for pid, slug in [(ROUTER, 'openrouter/free'), (ZEN, 'big-pickle')]:
            row = next(x for x in CATALOG if x['id'] == pid.split('@')[1])
            self.assertEqual(row['values']['model'], slug)
            require_provider_config(pid, row['values'])
        for bad in ['http://openrouter.ai/api/v1', 'https://openrouter.ai/api/v1?x=1',
                    'https://openrouter.ai@other.invalid/api/v1', 'https://openrouter.ai:8443/api/v1']:
            with self.subTest(bad=bad), self.assertRaises(RuntimeError):
                require_provider_config(ROUTER, dict(GOOD, base_url=bad))

    def test_actual_speech_catalog_ids_allow_only_local_backends(self):
        from providers.stt_whisper import PROVIDER as whisper
        from providers.tts_piper import PROVIDER as piper
        from providers.tts_system import PROVIDER as system
        for decl in (whisper, piper, system):
            row = next(x for x in decl['catalog'] if x.get('local'))
            pid = decl['id'] + '@' + row['id']
            require_provider_config(pid, row['values'])
        for pid, cfg in [('whisper@local', {'backend':'api'}), ('whisper@groq', {}),
                         ('whisper@openai', {}), ('elevenlabs@elevenlabs', {})]:
            with self.subTest(pid=pid), self.assertRaises(RuntimeError):
                require_provider_config(pid, cfg)

    def test_sidecar_skips_invalid_endpoint(self):
        with patch.object(gemini, '_provider_settings', return_value=(ROUTER, True)), \
             patch.object(cm, 'get_provider_config', side_effect=lambda p: dict(GOOD, base_url='https://wrong.invalid') if p == ROUTER else {}):
            self.assertEqual(gemini._provider_rungs(gemini.SMART), ())


class GeminiRuntimeTests(unittest.TestCase):
    def test_attestation_is_strict_and_key_specific(self):
        for val in [False, None, 'false', 'true', 1, [], {}]:
            with self.subTest(val=val), patch.object(cm, 'load_api_keys', return_value={'gemini_api_key':'dummy','providers':{'gemini_free_tier_confirmed':val}}):
                self.assertFalse(cm.gemini_free_tier_confirmed())
                self.assertFalse(cm.gemini_request_allowed('dummy'))
        with patch.object(cm, 'load_api_keys', return_value={'gemini_api_key':'dummy','providers':{'gemini_free_tier_confirmed':True}}):
            self.assertTrue(cm.gemini_request_allowed('dummy'))
            self.assertFalse(cm.gemini_request_allowed('different'))

    def test_config_writes_revoke_on_key_change_without_losing_settings(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'api_keys.json'
            path.write_text(json.dumps({'gemini_api_key':'old','providers':{'gemini_free_tier_confirmed':True,'mode':'pipeline'},'assistant_name':'PAX'}))
            with patch.object(cm,'CONFIG_DIR',Path(d)), patch.object(cm,'CONFIG_FILE',path):
                cm.save_api_keys('old')
                self.assertTrue(cm.gemini_request_allowed('old'))
                cm.update_config(gemini_api_key='new')
                self.assertFalse(cm.gemini_request_allowed('new'))
                self.assertEqual(cm.load_api_keys()['assistant_name'], 'PAX')
                self.assertEqual(cm.get_providers()['mode'], 'pipeline')
                cm.save_gemini_free_tier_confirmed(True)
                self.assertTrue(cm.gemini_request_allowed('new'))
                cm.save_api_keys('third')
                self.assertFalse(cm.gemini_request_allowed('third'))

    def test_direct_client_blocks_before_sdk_import(self):
        with patch.object(cm, 'gemini_request_allowed', return_value=False):
            with self.assertRaisesRegex(RuntimeError, 'billing-disabled'):
                gemini.client(key='synthetic')

    def test_background_job_uses_only_approved_provider_when_gemini_unconfirmed(self):
        rung = gemini.PROVIDER_PREFIX + ROUTER
        with patch.object(gemini, 'api_key', return_value='synthetic'), \
             patch.object(cm, 'gemini_request_allowed', return_value=False), \
             patch.object(gemini, '_provider_rungs', return_value=(rung,)), \
             patch.object(brain, '_ask_gemini') as unsafe, \
             patch.object(brain, '_ask_provider', return_value={'text':'done','calls':[]}) as safe:
            self.assertEqual(brain.ask('system', [], None)['text'], 'done')
            unsafe.assert_not_called()
            safe.assert_called_once_with(rung, 'system', [], None)

    def test_background_job_fails_closed_if_no_approved_provider(self):
        with patch.object(gemini, 'api_key', return_value='synthetic'), \
             patch.object(cm, 'gemini_request_allowed', return_value=False), \
             patch.object(gemini, '_provider_rungs', return_value=()), \
             patch.object(brain, '_ask_gemini') as unsafe:
            with self.assertRaises(brain.NoModel) as err:
                brain.ask('system', [], None)
            self.assertFalse(err.exception.transient)
            unsafe.assert_not_called()


if __name__ == '__main__':
    unittest.main()
