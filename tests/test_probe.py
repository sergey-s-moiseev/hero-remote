from unittest import TestCase
from unittest.mock import patch

from hero_remote import probe


class ProbeTests(TestCase):
    def test_offline_uses_real_adapters_without_credentials_or_network(self):
        with patch.object(probe, "load_credentials", side_effect=AssertionError("key read")), \
             patch("socket.getaddrinfo", side_effect=AssertionError("network")):
            for provider in ("auto", "jev", "deepseek"):
                with self.subTest(provider=provider):
                    result = probe.run_probe(provider=provider)
                    self.assertEqual(result["mode"], "rehearsal")
                    self.assertEqual(result["accounted_usd"], "0")
                    self.assertEqual(result["provider"], "jev" if provider == "auto" else provider)
                    self.assertIn(result["decision"]["action_id"], result["available_actions"])
                    self.assertTrue(result["simulated_usage"])
                    self.assertEqual(len(result["attempts"]), 1)

    def test_missing_live_key_prevents_dispatch(self):
        with patch.object(probe, "load_credentials", return_value={}):
            with self.assertRaisesRegex(ValueError, "deepseek"):
                probe.run_probe(provider="deepseek", live=True)

    def test_live_probe_accounts_mocked_responses_and_uses_unique_ids(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from hero_remote.decisions import Decision
        from hero_remote.ledger import SQLiteBudget

        token = "test-credential"
        transport = probe.rehearsal_transport("jev", Decision("attack", "fight"))
        def provider(received):
            self.assertEqual(token, received)
            return probe.JevProvider(received, transport=transport)

        with TemporaryDirectory() as directory:
            def budget(run_limit_usd):
                return SQLiteBudget(run_limit_usd, Path(directory) / "usage.sqlite3")

            with patch.dict(probe.PROVIDERS, {"jev": provider}), \
                 patch.object(probe, "load_credentials", return_value={"jev": token}), \
                 patch("hero_remote.ledger.SQLiteBudget", side_effect=budget):
                first, second = (probe.run_probe(provider="jev", live=True) for _ in range(2))
        self.assertNotEqual(first["decision_id"], second["decision_id"])
        self.assertNotIn(token, json.dumps(first, default=str))
        self.assertEqual(first["decision"]["action_id"], "attack")
        self.assertGreater(float(first["accounted_usd"]), 0)
        self.assertFalse(first["simulated_usage"])
