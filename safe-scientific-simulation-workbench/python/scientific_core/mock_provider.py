"""Deterministic mock provider for accounting tests.

The usage figures are synthetic: prompt_tokens is based on the rendered
message length and completion_tokens is fixed. They are not live usage.
"""
from __future__ import annotations

import json


class MockProvider:
    name, version, deterministic, network = "mock-synthetic", "1", True, False

    def __init__(self, candidate):
        self.candidate = candidate

    def parse(self, prompt, feedback=None, previous=None, attempt=1):
        messages = [{"role": "system", "content": "mock"}, {"role": "user", "content": prompt}]
        prompt_tokens = len(json.dumps(messages)) // 4
        completion_tokens = max(1, len(json.dumps(self.candidate)) // 4)
        usage = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        }
        return json.loads(json.dumps(self.candidate)), {
            "provenance": {}, "flags": [], "parser": self.name, "attempt": attempt, "usage": usage,
        }
