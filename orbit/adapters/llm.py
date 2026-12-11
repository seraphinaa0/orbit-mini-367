"""Interface only: Run A does not call network services."""
from typing import Protocol

class LLM(Protocol):
    def generate(self, prompt: str) -> str: ...

class StubLLM:
    def generate(self, prompt: str) -> str:
        raise NotImplementedError("LLM integration is outside Run A")
