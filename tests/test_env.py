from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from agentgen.env import load_dotenv


class DotenvLoaderTest(unittest.TestCase):
    def test_loads_simple_env_file_without_overwriting_existing_values(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            env_path.write_text(
                "\n".join(
                    [
                        "# comment",
                        "OPENAI_API_KEY=test-openai-key",
                        "export NVIDIA_API_KEY='test-nvidia-key'",
                        'OLLAMA_HOST="http://127.0.0.1:11434"',
                    ]
                ),
                encoding="utf-8",
            )
            original = os.environ.get("OPENAI_API_KEY")
            os.environ["OPENAI_API_KEY"] = "existing"
            try:
                loaded = load_dotenv(env_path)
                self.assertTrue(loaded)
                self.assertEqual(os.environ["OPENAI_API_KEY"], "existing")
                self.assertEqual(os.environ["NVIDIA_API_KEY"], "test-nvidia-key")
                self.assertEqual(os.environ["OLLAMA_HOST"], "http://127.0.0.1:11434")
            finally:
                if original is None:
                    os.environ.pop("OPENAI_API_KEY", None)
                else:
                    os.environ["OPENAI_API_KEY"] = original
                os.environ.pop("NVIDIA_API_KEY", None)
                os.environ.pop("OLLAMA_HOST", None)

    def test_returns_false_when_file_is_missing(self) -> None:
        self.assertFalse(load_dotenv(Path("/tmp/nonexistent-agentgen-dotenv-file")))


if __name__ == "__main__":
    unittest.main()
