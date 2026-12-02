import json
import ssl
import unittest
from unittest.mock import Mock, patch

from hero_remote.decisions import Decision, Mind
from hero_remote.providers import DeepSeekProvider, JevProvider, ProviderError


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.observation = Mind.from_seed("hero", 4).observe(
            "negative_sign", "survive", {"hp": 30}, ("persist", "reconsider"))
        self.option = {"action_id": "persist", "reason_code": "continue",
                       "interpretation_id": "trial"}

    def test_choice_maps_one_option_to_complete_interpretation(self):
        post = Mock(return_value={"model": "jev-1.14.0", "answers": {"decision": {
            "type": "choice", "choice": "persist", "confidence": 0.15}},
            "usage": {"input_tokens": 85, "output_tokens": 14}})
        adapter = JevProvider("test-only", transport=post)
        result = adapter.decide(self.observation, "d1", 2.5)
        self.assertEqual(result.decision, Decision(**self.option))
        self.assertEqual(result.confidence, 0.15)
        url, _, body, timeout = post.call_args.args
        self.assertEqual(url, "https://api.typesafe.ai/v1/systemone")
        self.assertEqual(timeout, 2.5)
        self.assertEqual(body["state"]["decision_id"], "d1")
        self.assertEqual(body["questions"]["decision"]["criteria"]["persist"], self.option)
        self.assertEqual(post.call_count, 1)

    def test_flash_returns_only_offered_pair_and_preserves_usage_on_rejection(self):
        response = {"model": "deepseek-flash", "usage": {"prompt_tokens": 92, "completion_tokens": 15},
                    "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(self.option)}}]}
        post = Mock(return_value=response)
        adapter = DeepSeekProvider("test-only", transport=post)
        result = adapter.decide(self.observation, "d2", 1)
        self.assertEqual(result.decision, Decision(**self.option))
        body = post.call_args.args[2]
        self.assertEqual(body["thinking"], {"type": "disabled"})
        self.assertEqual(body["max_tokens"], 192)
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertIn(self.option, json.loads(body["messages"][1]["content"])["options"])
        response["choices"][0]["message"]["content"] = json.dumps({**self.option, "interpretation_id": "approval"})
        with self.assertRaises(ProviderError) as error:
            adapter.decide(self.observation, "d2", 1)
        self.assertEqual((error.exception.input_tokens, error.exception.output_tokens), (92, 15))

    def test_http_failure_hides_response_and_does_not_follow_redirect(self):
        with patch("hero_remote.providers.http.client.HTTPSConnection") as factory:
            connection = factory.return_value
            connection.getresponse.return_value.status = 307
            with self.assertRaisesRegex(ProviderError, "^http_307$"):
                JevProvider("test-only").decide(self.observation, "d3", 1)
            self.assertEqual(connection.request.call_count, 1)
            connection.close.assert_called_once()

    def test_tls_verification_failure_has_distinct_diagnostic(self):
        with patch("hero_remote.providers.http.client.HTTPSConnection") as factory:
            factory.return_value.request.side_effect = ssl.SSLCertVerificationError(
                "sensitive transport detail")
            with self.assertRaisesRegex(ProviderError, "^tls_certificate$"):
                JevProvider("test-only").decide(self.observation, "d4", 1)
