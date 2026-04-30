from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

@dataclass(frozen=True)
class ModuleConfig:
    code: str               # "ESGC" | "BCB"
    display_name: str
    lectures_dir: Path
    open_book_dir: Path
    header_colour: str      # hex, e.g. "#228B22"
    subheader_colour: str

MODULES: dict[str, ModuleConfig] = {
    "ESGC": ModuleConfig(
        code="ESGC",
        display_name="Ecosystems, Sustainability & Global Change",
        lectures_dir=PROJECT_ROOT / "Modules" / "ESGC" / "ESGC_LECTURES",
        open_book_dir=PROJECT_ROOT / "Modules" / "ESGC" / "ESGC_Open_Book",
        header_colour="#228B22",
        subheader_colour="#006400",
    ),
    "BCB": ModuleConfig(
        code="BCB",
        display_name="Biodiversity & Conservation Biology",
        lectures_dir=PROJECT_ROOT / "Modules" / "B&CB" / "BCB_LECTURES",
        open_book_dir=PROJECT_ROOT / "Modules" / "B&CB" / "BCB_Open_Book",
        header_colour="#1E5BA8",
        subheader_colour="#0E3D6F",
    ),
}

VAULT_DIR = PROJECT_ROOT / "ObsidianVault"
VAULT_LECTURES = VAULT_DIR / "lectures"
VAULT_CONCEPTS = VAULT_DIR / "concepts"
VAULT_PERSONAL = VAULT_DIR / "personal"
STATE_DIR = PROJECT_ROOT / "pipeline" / "state"
MANIFEST_PATH = STATE_DIR / "manifest.json"

CLAUDE_MODEL = "claude-opus-4-7"
