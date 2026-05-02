"""Stage 5: cross-reference validator.

Pure Python. Parses generated .docx files for ``see L## §X "..."`` cross-refs
and verifies each resolves to a real lecture + section in the same module's
vault. Non-zero unresolved → exit 1 from the runner.
"""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

import frontmatter

from pipeline.course import CourseConfig

# Match: see L05 §B "Decomposition cascades"
_REF_RE = re.compile(r'see\s+(L\d{2})\s+§([A-Z])\s+[""]([^""]+)[""]')
_SECTION_RE = re.compile(r'^###\s+([A-Z])[.\):\s—-]', flags=re.MULTILINE)


def extract_cross_refs_from_docx(docx_path: Path) -> list[tuple[str, str, str]]:
    with zipfile.ZipFile(docx_path) as z:
        body = z.read("word/document.xml").decode("utf-8")
    text = re.sub(r"<[^>]+>", " ", body)
    refs: list[tuple[str, str, str]] = []
    for m in _REF_RE.finditer(text):
        refs.append((m.group(1), m.group(2), m.group(3)))
    return refs


def parse_section_letters_from_md(md_text: str) -> set[str]:
    return set(_SECTION_RE.findall(md_text))


def validate_cross_refs(docx_dir: Path, vault_lectures_dir: Path, module: str) -> list[str]:
    """Return human-readable issue strings; empty list = all refs resolve."""
    code_index: dict[str, tuple[Path, set[str]]] = {}
    for lec_path in vault_lectures_dir.glob(f"{module}_L*.md"):
        post = frontmatter.loads(lec_path.read_text())
        if post.get("module") != module:
            continue
        code = post.get("lecture_code")
        if not code:
            continue
        code_index[code] = (lec_path, parse_section_letters_from_md(post.content))

    issues: list[str] = []
    for docx_path in docx_dir.glob("*.docx"):
        refs = extract_cross_refs_from_docx(docx_path)
        for code, section, _title in refs:
            if code not in code_index:
                issues.append(f"{docx_path.name}: refers to {code} §{section} but {code} is not in {module} vault")
                continue
            _, letters = code_index[code]
            if section not in letters:
                issues.append(f"{docx_path.name}: refers to {code} §{section} but that lecture has no §{section}")
    return issues


def run_stage5(course: CourseConfig, modules: list[str] | None = None) -> int:
    """Returns count of unresolved refs. Writes report to course state dir."""
    targets = modules or course.module_codes
    all_issues: list[str] = []
    for module in targets:
        binder_dir = course.module_binder_dir(module)
        if not binder_dir.exists():
            continue
        all_issues.extend(validate_cross_refs(binder_dir, course.vault_lectures, module))

    course.state_dir.mkdir(parents=True, exist_ok=True)
    report_path = course.validation_report_path
    if all_issues:
        report_path.write_text("# Cross-reference validation report\n\n" + "\n".join(f"- {i}" for i in all_issues) + "\n")
    else:
        report_path.write_text("# Cross-reference validation report\n\nAll cross-references resolve.\n")
    print(f"  unresolved cross-refs: {len(all_issues)}")
    return len(all_issues)
