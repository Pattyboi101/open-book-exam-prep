"""Pipeline entrypoint.

Usage:
    python -m pipeline.run --course <path>
    python -m pipeline.run --course <path> --module <MODULE_CODE>
    python -m pipeline.run --course <path> --skip-stage1
    python -m pipeline.run --course <path> --skip-verify
"""
from __future__ import annotations

import argparse
import sys
import time

from pipeline.claude_client import ClaudeClient
from pipeline.concepts import run_stage2
from pipeline.course import CourseConfig, load_course
from pipeline.docx_gen import run_stage3
from pipeline.extraction import extract_all
from pipeline.manifest import Manifest
from pipeline.validator import run_stage5
from pipeline.verification import run_stage4


def main() -> int:
    parser = argparse.ArgumentParser(description="Open-book pipeline runner")
    parser.add_argument("--course", required=True, help="Path to course directory or course.yaml")
    parser.add_argument(
        "--module", default=None,
        help="Restrict run to one module code (default: all modules in course.yaml)",
    )
    parser.add_argument(
        "--skip-stage1", action="store_true",
        help="Skip Stage 1 extraction; only re-aggregate concepts and regenerate .docx",
    )
    parser.add_argument(
        "--skip-verify", action="store_true",
        help="Skip Stage 4 source-traceability verification",
    )
    args = parser.parse_args()

    course = load_course(args.course)
    course.ensure_dirs()

    manifest = Manifest(course.manifest_path)
    client = ClaudeClient(model=course.pipeline_defaults.model)

    if args.module:
        if args.module not in course.module_codes:
            print(f"ERROR: --module {args.module} not in course.yaml modules ({course.module_codes})")
            return 2
        targets = [args.module]
    else:
        targets = course.module_codes

    started = time.time()

    if not args.skip_stage1:
        print("== Stage 1: Extraction ==")
        for module in targets:
            print(f"[{module}]")
            extract_all(course, module, client, manifest)

    print("== Stage 2: Concept aggregation + canonicalisation ==")
    run_stage2(course, client)

    print("== Stage 3: .docx generation ==")
    run_stage3(course, client, modules=targets)

    high_flags = 0
    if not args.skip_verify:
        print("== Stage 4: Source-traceability verification ==")
        high_flags = run_stage4(course, client, manifest, modules=targets)

    print("== Stage 5: Cross-reference validation ==")
    unresolved = run_stage5(course, modules=targets)

    elapsed = time.time() - started
    print(f"\nDone in {elapsed:.1f}s. Outputs in:")
    for module in targets:
        print(f"  {course.module_binder_dir(module)}")
    print(f"\nQuality gates: {high_flags} HIGH verification flags, {unresolved} unresolved cross-refs.")
    print(f"Reports: {course.verification_dir}/  +  {course.validation_report_path}")

    return 1 if unresolved > 0 else 0


if __name__ == "__main__":
    sys.exit(main() or 0)
