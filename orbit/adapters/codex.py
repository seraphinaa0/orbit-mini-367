"""Local Codex CLI wrapper. Calling this adapter is explicit; tests mock it."""
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess

@dataclass(frozen=True)
class CodexResult:
    stdout: str
    exit_code: int
    token_usage: dict | None
    stderr: str = ""

def run(prompt, workspace, *, timeout=120):
    if timeout <= 0:
        raise ValueError("Timeout must be positive")
    result = subprocess.run(
        ["codex", "exec", "--sandbox", "workspace-write", "--json", "-"],
        input=prompt, cwd=Path(workspace), text=True, capture_output=True,
        timeout=timeout, check=False,
    )
    usage = None
    for line in result.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict) and isinstance(event.get("usage"), dict):
            usage = event["usage"]
    return CodexResult(result.stdout, result.returncode, usage, result.stderr)
