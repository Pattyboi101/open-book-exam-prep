from pathlib import Path

from pipeline.claude_client import ClaudeClient
from pipeline.config import MODULES, VAULT_LECTURES, STATE_DIR
from pipeline.manifest import Manifest

PROMPT_PATH = Path(__file__).parent / "prompts" / "verification.md"
VERIFICATION_DIR = STATE_DIR / "verification"

def verify_lecture(
    lecture_path: Path,
    source_path: Path,
    client: ClaudeClient,
) -> Path:
    VERIFICATION_DIR.mkdir(parents=True, exist_ok=True)
    out_path = VERIFICATION_DIR / f"{lecture_path.stem}.md"

    user_msg = (
        f"<lecture_markdown>\n{lecture_path.read_text()}\n</lecture_markdown>\n\n"
        "Audit this markdown against the attached source slides. Flag unsupported claims."
    )
    body = client.complete(
        system=PROMPT_PATH.read_text(),
        user_message=user_msg,
        document_path=source_path,
        max_tokens=4000,
    )
    out_path.write_text(body)
    return out_path

def run_stage4(client: ClaudeClient, manifest: Manifest, modules: list[str] | None = None):
    targets = modules or list(MODULES.keys())
    high_flags = 0
    for module in targets:
        cfg = MODULES[module]
        for mod, entry in manifest.all_lectures(module):
            # Find vault .md and source file by source filename
            source = cfg.lectures_dir / entry.source_filename
            if not source.exists():
                continue
            # Match vault .md by code prefix
            matches = list(VAULT_LECTURES.glob(f"{module}_{entry.code}_*.md"))
            if not matches:
                continue
            lec_path = matches[0]
            try:
                report = verify_lecture(lec_path, source, client)
                content = report.read_text()
                high_flags += content.count("**[HIGH]**")
                print(f"  verified: {lec_path.name} -> {report.name}")
            except Exception as e:
                print(f"  FAILED verification {lec_path.name}: {e}")
    print(f"  total HIGH-severity flags: {high_flags}")
    return high_flags
