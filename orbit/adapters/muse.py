"""Manual, file-based handoff to a human-operated Muse session."""
from pathlib import Path
import re

class MuseAdapter:
    def __init__(self, directory):
        self.directory = Path(directory)

    def _path(self, task_id, suffix):
        task_id = str(task_id)
        if not re.fullmatch(r"[A-Za-z0-9_-]+", task_id):
            raise ValueError("Task id must be a safe filename component")
        return self.directory / f"{task_id}.{suffix}.md"

    def write_brief(self, task_id, brief):
        path = self._path(task_id, "brief")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as stream:
            stream.write(brief)
        return path

    def read_result(self, task_id):
        return self._path(task_id, "result").read_text(encoding="utf-8")
