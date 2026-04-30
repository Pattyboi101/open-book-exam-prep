import json
from dataclasses import dataclass, field, asdict
from pathlib import Path

@dataclass
class LectureEntry:
    source_filename: str
    content_hash: str
    code: str  # "L01", "L02", ...

class Manifest:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.modules: dict[str, list[LectureEntry]] = {}
        if self.path.exists():
            self._load()

    def _load(self):
        data = json.loads(self.path.read_text())
        self.modules = {
            mod: [LectureEntry(**e) for e in entries]
            for mod, entries in data.items()
        }

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            mod: [asdict(e) for e in entries]
            for mod, entries in self.modules.items()
        }
        self.path.write_text(json.dumps(data, indent=2))

    @staticmethod
    def _strip_done(name: str) -> str:
        return name[5:] if name.startswith("DONE_") else name

    def _next_code(self, module: str) -> str:
        existing = self.modules.get(module, [])
        return f"L{len(existing) + 1:02d}"

    def register(self, module: str, source_filename: str, content_hash: str) -> str:
        entries = self.modules.setdefault(module, [])
        for e in entries:
            if e.source_filename == source_filename:
                e.content_hash = content_hash  # update hash, keep code
                self._save()
                return e.code
        code = self._next_code(module)
        entries.append(LectureEntry(source_filename, content_hash, code))
        self._save()
        return code

    def register_batch(self, module: str, files: list[tuple[str, str]]):
        """First-run batch: sort alphabetically (ignoring DONE_) before assigning codes."""
        existing_names = {e.source_filename for e in self.modules.get(module, [])}
        new_files = [(n, h) for n, h in files if n not in existing_names]
        new_files.sort(key=lambda x: self._strip_done(x[0]).lower())
        for name, h in new_files:
            self.register(module, name, h)

    def code_for(self, module: str, source_filename: str) -> str | None:
        for e in self.modules.get(module, []):
            if e.source_filename == source_filename:
                return e.code
        return None

    def should_skip_extraction(self, module: str, source_filename: str, content_hash: str) -> bool:
        for e in self.modules.get(module, []):
            if e.source_filename == source_filename:
                return e.content_hash == content_hash
        return False

    def all_lectures(self, module: str | None = None) -> list[tuple[str, LectureEntry]]:
        out = []
        mods = [module] if module else list(self.modules.keys())
        for mod in mods:
            for e in self.modules.get(mod, []):
                out.append((mod, e))
        return out
