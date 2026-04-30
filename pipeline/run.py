import argparse
import sys
import time
from pathlib import Path

from pipeline.claude_client import ClaudeClient
from pipeline.concepts import run_stage2
from pipeline.config import (
    MODULES, MANIFEST_PATH, STATE_DIR, VAULT_LECTURES, VAULT_CONCEPTS, VAULT_PERSONAL,
)
from pipeline.docx_gen import run_stage3
from pipeline.extraction import extract_all
from pipeline.manifest import Manifest
from pipeline.validator import run_stage5
from pipeline.verification import run_stage4

def ensure_dirs():
    for d in (VAULT_LECTURES, VAULT_CONCEPTS, VAULT_PERSONAL, STATE_DIR):
        d.mkdir(parents=True, exist_ok=True)

def main():
    parser = argparse.ArgumentParser(description="Open-book pipeline runner")
    parser.add_argument(
        "--module", choices=list(MODULES.keys()), default=None,
        help="Restrict run to one module (default: all)",
    )
    parser.add_argument(
        "--skip-stage1", action="store_true",
        help="Skip extraction; only re-aggregate concepts and regenerate .docx",
    )
    parser.add_argument(
        "--skip-verify", action="store_true",
        help="Skip Stage 4 source-traceability verification (faster but no hallucination audit)",
    )
    args = parser.parse_args()

    ensure_dirs()
    manifest = Manifest(MANIFEST_PATH)
    client = ClaudeClient()

    targets = [args.module] if args.module else list(MODULES.keys())
    started = time.time()

    if not args.skip_stage1:
        print("== Stage 1: Extraction ==")
        for module in targets:
            print(f"[{module}]")
            extract_all(module, client, manifest)

    print("== Stage 2: Concept aggregation + canonicalisation ==")
    run_stage2(client)

    print("== Stage 3: .docx generation ==")
    run_stage3(client, modules=targets)

    high_flags = 0
    if not args.skip_verify:
        print("== Stage 4: Source-traceability verification ==")
        high_flags = run_stage4(client, manifest, modules=targets)

    print("== Stage 5: Cross-reference validation ==")
    unresolved = run_stage5(modules=targets)

    elapsed = time.time() - started
    print(f"\nDone in {elapsed:.1f}s. Outputs in:")
    for module in targets:
        print(f"  {MODULES[module].open_book_dir}")
    print(f"\nQuality gates: {high_flags} HIGH verification flags, {unresolved} unresolved cross-refs.")
    print(f"Reports: {STATE_DIR / 'verification'}/  +  {STATE_DIR / 'validation_report.md'}")

    # Non-zero exit if validation failed (Stage 5 unresolved refs are deterministic, so should be 0)
    return 1 if unresolved > 0 else 0

if __name__ == "__main__":
    sys.exit(main() or 0)
