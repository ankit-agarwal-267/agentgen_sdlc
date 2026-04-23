from __future__ import annotations

import json
import unittest

from agentgen.models.http import HttpResult
from agentgen.models.providers.nvidia import NVIDIAModelClient
from agentgen.models.providers.ollama import OllamaModelClient
from agentgen.models.providers.openai import OpenAIModelClient
from agentgen.schemas.artifacts import SpecificationArtifact
from agentgen.schemas.session import ModelConfig


class FakeTransport:
    def __init__(self, response_body: dict) -> None:
        self.response_body = response_body
        self.calls: list[tuple[str, dict[str, str], dict, float]] = []

    def post_json(self, url: str, headers: dict[str, str], payload: dict, timeout: float = 60.0) -> HttpResult:
        self.calls.append((url, headers, payload, timeout))
        return HttpResult(status_code=200, body=json.dumps(self.response_body))


class ProviderClientTest(unittest.TestCase):
    def test_openai_client_parses_structured_response(self) -> None:
        response_payload = {
            "output": [
                {
                    "content": [
                        {
                            "type": "output_text",
                            "text": json.dumps(
                                {
                                    "created_by": "architect",
                                    "state": "spec_planning",
                                    "summary": "spec",
                                    "requirements": ["r1"],
                                    "assumptions": ["a1"],
                                    "milestones": ["m1"],
                                    "acceptance_criteria": ["c1"],
                                }
                            ),
                        }
                    ]
                }
            ]
        }
        transport = FakeTransport(response_payload)
        client = OpenAIModelClient(transport=transport)
        result = client.generate_structured(
            model_config=ModelConfig(provider="openai", model="gpt-test", extra={"api_key": "test-key"}),
            system_prompt="system",
            user_prompt="user",
            response_model=SpecificationArtifact,
        )
        self.assertEqual(result.summary, "spec")
        self.assertTrue(transport.calls[0][0].endswith("/responses"))
        self.assertEqual(transport.calls[0][1]["Authorization"], "Bearer test-key")

    def test_ollama_client_parses_structured_response(self) -> None:
        response_payload = {
            "message": {
                "content": json.dumps(
                    {
                        "created_by": "architect",
                        "state": "spec_planning",
                        "summary": "spec",
                        "requirements": ["r1"],
                        "assumptions": ["a1"],
                        "milestones": ["m1"],
                        "acceptance_criteria": ["c1"],
                    }
                )
            }
        }
        transport = FakeTransport(response_payload)
        client = OllamaModelClient(transport=transport)
        result = client.generate_structured(
            model_config=ModelConfig(provider="ollama", model="llama3.1"),
            system_prompt="system",
            user_prompt="user",
            response_model=SpecificationArtifact,
        )
        self.assertEqual(result.summary, "spec")
        self.assertTrue(transport.calls[0][0].endswith("/api/chat"))
        self.assertEqual(transport.calls[0][2]["stream"], False)

    def test_nvidia_client_parses_structured_response(self) -> None:
        response_payload = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "created_by": "architect",
                                "state": "spec_planning",
                                "summary": "spec",
                                "requirements": ["r1"],
                                "assumptions": ["a1"],
                                "milestones": ["m1"],
                                "acceptance_criteria": ["c1"],
                            }
                        )
                    }
                }
            ]
        }
        transport = FakeTransport(response_payload)
        client = NVIDIAModelClient(transport=transport)
        result = client.generate_structured(
            model_config=ModelConfig(provider="nvidia", model="openai/gpt-oss-20b", extra={"api_key": "test-key"}),
            system_prompt="system",
            user_prompt="user",
            response_model=SpecificationArtifact,
        )
        self.assertEqual(result.summary, "spec")
        self.assertTrue(transport.calls[0][0].endswith("/chat/completions"))
        self.assertEqual(transport.calls[0][1]["Authorization"], "Bearer test-key")
        self.assertEqual(transport.calls[0][2]["model"], "openai/gpt-oss-20b")
        self.assertEqual(transport.calls[0][3], 180.0)

    def test_nvidia_client_uses_configured_timeout(self) -> None:
        response_payload = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "created_by": "architect",
                                "state": "spec_planning",
                                "summary": "spec",
                                "requirements": ["r1"],
                                "assumptions": ["a1"],
                                "milestones": ["m1"],
                                "acceptance_criteria": ["c1"],
                            }
                        )
                    }
                }
            ]
        }
        transport = FakeTransport(response_payload)
        client = NVIDIAModelClient(transport=transport)
        client.generate_structured(
            model_config=ModelConfig(
                provider="nvidia",
                model="minimaxai/minimax-m2.7",
                extra={"api_key": "test-key", "request_timeout": 300},
            ),
            system_prompt="system",
            user_prompt="user",
            response_model=SpecificationArtifact,
        )
        self.assertEqual(transport.calls[0][3], 300.0)


if __name__ == "__main__":
    unittest.main()
