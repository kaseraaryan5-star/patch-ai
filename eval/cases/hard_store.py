import json
from pathlib import Path


class TaskStore:
    def __init__(self, path):
        self.path = Path(path)
        self.tasks = []

    def load(self):
        if self.path.exists():
            text = self.path.read_text()
            self.tasks = json.loads(text, encoding="utf-8")

    def add(self, title):
        self.tasks.append({"title": title, "done": False})

    def save(self):
        self.path.write_text(json.dumps(self.tasks, indent=2))
