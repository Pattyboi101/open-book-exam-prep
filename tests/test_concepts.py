from pathlib import Path
from pipeline.concepts import (
    extract_wikilinks,
    slug_for_concept,
    aggregate_appearances,
)

def test_extract_wikilinks_finds_concepts_only():
    text = "This involves [[trophic cascade]] and [[habitat fragmentation]]. Not [[L05_other]]."
    links = extract_wikilinks(text)
    # filter excludes lecture-style links (start with L## or contain underscore from filename)
    assert "trophic cascade" in links
    assert "habitat fragmentation" in links
    assert "L05_other" not in links

def test_slug_for_concept_normalises():
    assert slug_for_concept("Trophic Cascade") == "trophic-cascade"
    assert slug_for_concept("habitat fragmentation") == "habitat-fragmentation"
    assert slug_for_concept("R/K Selection") == "r-k-selection"

def test_aggregate_appearances_groups_by_concept_with_excerpts(tmp_path):
    (tmp_path / "ESGC_L01_x.md").write_text(
        "---\nmodule: ESGC\nlecture_code: L01\n---\n"
        "# L01\n### A. Cascade\nKeystone removal triggers a [[trophic cascade]] across multiple trophic levels.\nBody continues."
    )
    (tmp_path / "ESGC_L02_y.md").write_text(
        "---\nmodule: ESGC\nlecture_code: L02\n---\n"
        "# L02\n### B. Recovery\nReintroduction reverses the [[trophic cascade]] only when prey populations rebound.\n[[habitat fragmentation]] interacts."
    )
    aggs = aggregate_appearances(tmp_path)
    assert "trophic cascade" in aggs
    assert len(aggs["trophic cascade"]) == 2
    assert {a["module"] for a in aggs["trophic cascade"]} == {"ESGC"}
    # Excerpts must be captured (C4 fix — concept synthesis grounded in actual content)
    excerpts = [a["excerpt"] for a in aggs["trophic cascade"]]
    assert any("keystone removal" in e.lower() for e in excerpts)
    assert any("reintroduction reverses" in e.lower() for e in excerpts)

def test_canonicalise_finds_plural_and_string_similar_pairs():
    from pipeline.concepts import find_merge_candidates
    # Note: aggregate_appearances lowercases keys, so production input is always lowercase.
    aggs = {
        "trophic cascade": [{"module": "ESGC"}],
        "trophic cascades": [{"module": "ESGC"}],          # plural variant
        "habitat fragmentation": [{"module": "ESGC"}],     # unrelated
        "habitat-fragmentation": [{"module": "ESGC"}],     # hyphen variant
    }
    candidates = find_merge_candidates(aggs)
    pairs = {tuple(sorted(p)) for p in candidates}
    assert ("trophic cascade", "trophic cascades") in pairs
    # Hyphen-vs-space variant should also be flagged by string similarity
    assert ("habitat fragmentation", "habitat-fragmentation") in pairs
    # Unrelated pairs should NOT show up
    assert ("habitat fragmentation", "trophic cascade") not in pairs
