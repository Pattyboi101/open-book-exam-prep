import re

AUTO_START = "<!-- AUTO-START -->"
AUTO_END = "<!-- AUTO-END -->"

_PATTERN = re.compile(
    re.escape(AUTO_START) + r".*?" + re.escape(AUTO_END),
    flags=re.DOTALL,
)

def replace_auto_zone(existing: str, new_auto_content: str) -> str:
    """Replace content between AUTO-START/END markers, preserving everything else.

    If markers don't exist in the input, prepends a fresh AUTO block at the top
    (preserving existing content below).
    """
    block = f"{AUTO_START}\n{new_auto_content}\n{AUTO_END}"

    if AUTO_START in existing and AUTO_END in existing:
        return _PATTERN.sub(block, existing, count=1)

    if existing.strip():
        return block + "\n\n" + existing
    return block + "\n"

def extract_personal_zone(existing: str) -> str:
    """Return everything outside the AUTO markers (rare callers may need this)."""
    if AUTO_START not in existing:
        return existing
    return _PATTERN.sub("", existing).strip()
