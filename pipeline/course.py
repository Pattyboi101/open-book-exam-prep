"""Course configuration: load, validate, expose paths.

A "course" is a self-contained directory containing a course.yaml plus
sources/, vault/, binder/, papers/, pipeline_state/. Everything the
pipeline does flows through a CourseConfig instance loaded from that yaml.

This replaces the old hardcoded MODULES dict in pipeline/config.py.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


# ---------- dataclasses ----------

@dataclass(frozen=True)
class ModuleConfig:
    code: str
    display_name: str
    sources_dir: Path           # absolute, resolved from course root
    full_code: str | None = None
    header_colour: str = "#444444"
    subheader_colour: str = "#222222"


@dataclass(frozen=True)
class RubricCriterion:
    name: str
    weight: float
    descriptor: str


@dataclass(frozen=True)
class RubricBand:
    name: str
    min: float


@dataclass(frozen=True)
class RubricConfig:
    scale: float
    criteria: list[RubricCriterion]
    bands: list[RubricBand] = field(default_factory=list)

    def band_for(self, mark: float) -> str | None:
        if not self.bands:
            return None
        for band in sorted(self.bands, key=lambda b: -b.min):
            if mark >= band.min:
                return band.name
        return None


@dataclass(frozen=True)
class PaperConfig:
    short_form: int = 4
    essay: int = 1
    target_minutes: int = 60
    no_repeat_within: int = 2


@dataclass(frozen=True)
class PipelineDefaults:
    model: str = "claude-opus-4-7"
    prompt_caching: bool = True


@dataclass(frozen=True)
class CourseConfig:
    """All paths exposed by this object are absolute and resolved against
    the course root unless documented otherwise."""

    root: Path                              # course directory
    name: str
    modules: list[ModuleConfig]
    rubric: RubricConfig
    paper: PaperConfig
    pipeline_defaults: PipelineDefaults
    university: str | None = None
    level: str | None = None
    description: str | None = None

    # ---- path conventions ----

    @property
    def vault_dir(self) -> Path:
        return self.root / "vault"

    @property
    def vault_lectures(self) -> Path:
        return self.vault_dir / "lectures"

    @property
    def vault_concepts(self) -> Path:
        return self.vault_dir / "concepts"

    @property
    def vault_personal(self) -> Path:
        return self.vault_dir / "personal"

    @property
    def binder_dir(self) -> Path:
        return self.root / "binder"

    def module_binder_dir(self, code: str) -> Path:
        return self.binder_dir / code

    @property
    def combined_binder_dir(self) -> Path:
        return self.binder_dir / "Combined"

    @property
    def papers_dir(self) -> Path:
        return self.root / "papers"

    @property
    def state_dir(self) -> Path:
        return self.root / "pipeline_state"

    @property
    def manifest_path(self) -> Path:
        return self.state_dir / "manifest.json"

    @property
    def verification_dir(self) -> Path:
        return self.state_dir / "verification"

    @property
    def validation_report_path(self) -> Path:
        return self.state_dir / "validation_report.md"

    # ---- module lookup ----

    @property
    def module_codes(self) -> list[str]:
        return [m.code for m in self.modules]

    def module(self, code: str) -> ModuleConfig:
        for m in self.modules:
            if m.code == code:
                return m
        raise KeyError(f"unknown module code: {code} (have: {self.module_codes})")

    # ---- template resolution ----

    def template_path(self, name: str, package_dir: Path | None = None) -> Path:
        """Look up a template file. Course's templates/ overrides; pipeline
        package's templates/ falls back. ``package_dir`` defaults to
        ``pipeline/`` (the directory containing this module).
        """
        course_path = self.root / "templates" / name
        if course_path.exists():
            return course_path
        if package_dir is None:
            package_dir = Path(__file__).parent
        fallback = package_dir / "templates" / name
        if not fallback.exists():
            raise FileNotFoundError(
                f"template {name!r} not found in {course_path} or {fallback}"
            )
        return fallback

    def ensure_dirs(self) -> None:
        for d in (
            self.vault_lectures, self.vault_concepts, self.vault_personal,
            self.binder_dir, self.papers_dir, self.state_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)


# ---------- loader / validator ----------

_MODULE_CODE_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")


class CourseConfigError(ValueError):
    """Raised when a course.yaml is invalid."""


def load_course(course_path: str | Path) -> CourseConfig:
    """Load and validate a course.yaml. ``course_path`` may be either the
    course directory (containing course.yaml) or the course.yaml file
    itself."""
    course_path = Path(course_path).expanduser().resolve()
    if course_path.is_dir():
        root = course_path
        yaml_path = root / "course.yaml"
    else:
        yaml_path = course_path
        root = course_path.parent

    if not yaml_path.exists():
        raise CourseConfigError(f"course.yaml not found at {yaml_path}")

    raw = yaml.safe_load(yaml_path.read_text())
    if not isinstance(raw, dict):
        raise CourseConfigError(f"course.yaml at {yaml_path} must be a mapping")

    return _build_config(root, raw)


def _build_config(root: Path, data: dict[str, Any]) -> CourseConfig:
    course_block = data.get("course") or {}
    modules_block = data.get("modules") or []
    rubric_block = data.get("rubric") or {}
    paper_block = data.get("paper") or {}
    pipeline_block = data.get("pipeline") or {}

    if not course_block.get("name"):
        raise CourseConfigError("course.name is required")

    modules = _build_modules(root, modules_block)
    rubric = _build_rubric(rubric_block)
    paper = _build_paper(paper_block)
    pipeline_defaults = PipelineDefaults(
        model=pipeline_block.get("model", PipelineDefaults().model),
        prompt_caching=bool(pipeline_block.get("prompt_caching", True)),
    )

    return CourseConfig(
        root=root,
        name=course_block["name"],
        university=course_block.get("university"),
        level=course_block.get("level"),
        description=course_block.get("description"),
        modules=modules,
        rubric=rubric,
        paper=paper,
        pipeline_defaults=pipeline_defaults,
    )


def _build_modules(root: Path, raw: list[dict]) -> list[ModuleConfig]:
    if not raw:
        raise CourseConfigError("modules: must contain at least one entry")
    seen: set[str] = set()
    out: list[ModuleConfig] = []
    for i, m in enumerate(raw):
        code = (m.get("code") or "").strip()
        if not _MODULE_CODE_RE.match(code):
            raise CourseConfigError(
                f"modules[{i}].code must match ^[A-Z][A-Z0-9_]*$, got {code!r}"
            )
        if code in seen:
            raise CourseConfigError(f"duplicate module code: {code}")
        seen.add(code)

        display_name = m.get("display_name") or code
        sources_rel = m.get("sources_dir") or f"sources/{code}"
        sources_dir = (root / sources_rel).expanduser().resolve()

        out.append(ModuleConfig(
            code=code,
            display_name=display_name,
            full_code=m.get("full_code"),
            sources_dir=sources_dir,
            header_colour=m.get("header_colour", "#444444"),
            subheader_colour=m.get("subheader_colour", "#222222"),
        ))
    return out


def _build_rubric(raw: dict) -> RubricConfig:
    scale = float(raw.get("scale", 100))
    criteria_raw = raw.get("criteria") or []
    if not criteria_raw:
        raise CourseConfigError("rubric.criteria: must contain at least one entry")

    criteria: list[RubricCriterion] = []
    weight_sum = 0.0
    for i, c in enumerate(criteria_raw):
        name = c.get("name")
        weight = c.get("weight")
        descriptor = c.get("descriptor", "").strip()
        if not name:
            raise CourseConfigError(f"rubric.criteria[{i}].name is required")
        if weight is None or float(weight) < 0:
            raise CourseConfigError(
                f"rubric.criteria[{i}].weight must be non-negative number"
            )
        if not descriptor:
            raise CourseConfigError(
                f"rubric.criteria[{i}].descriptor is required (the marker needs to know what this criterion is asking for)"
            )
        criteria.append(RubricCriterion(name=name, weight=float(weight), descriptor=descriptor))
        weight_sum += float(weight)

    if abs(weight_sum - scale) > 0.001:
        raise CourseConfigError(
            f"rubric weights sum to {weight_sum}, expected {scale} (rubric.scale)"
        )

    bands_raw = raw.get("bands") or []
    bands: list[RubricBand] = []
    for i, b in enumerate(bands_raw):
        name = b.get("name")
        if not name:
            raise CourseConfigError(f"rubric.bands[{i}].name is required")
        if "min" not in b:
            raise CourseConfigError(f"rubric.bands[{i}].min is required")
        bands.append(RubricBand(name=name, min=float(b["min"])))

    return RubricConfig(scale=scale, criteria=criteria, bands=bands)


def _build_paper(raw: dict) -> PaperConfig:
    short_form = int(raw.get("short_form", 4))
    essay = int(raw.get("essay", 1))
    target_minutes = int(raw.get("target_minutes", 60))
    no_repeat_within = int(raw.get("no_repeat_within", 2))

    if short_form < 0 or essay < 0:
        raise CourseConfigError("paper.short_form and paper.essay must be >= 0")
    if short_form + essay < 1:
        raise CourseConfigError("paper.short_form + paper.essay must be >= 1")
    return PaperConfig(
        short_form=short_form,
        essay=essay,
        target_minutes=target_minutes,
        no_repeat_within=no_repeat_within,
    )
