import json
from pathlib import Path
from pipeline.manifest import Manifest

def test_assigns_L01_to_first_lecture(tmp_path):
    m = Manifest(tmp_path / "manifest.json")
    code = m.register("ESGC", "DONE_Alien_species.pdf", content_hash="abc123")
    assert code == "L01"

def test_assigns_codes_alphabetically_ignoring_done_prefix(tmp_path):
    m = Manifest(tmp_path / "manifest.json")
    m.register("ESGC", "DONE_Zebra.pdf", content_hash="h1")
    m.register("ESGC", "DONE_Alpha.pdf", content_hash="h2")
    # assigned on first ingest and never reshuffled — Zebra=L01, Alpha=L02
    assert m.code_for("ESGC", "DONE_Zebra.pdf") == "L01"
    assert m.code_for("ESGC", "DONE_Alpha.pdf") == "L02"

def test_first_run_sorts_alphabetically_when_registering_batch(tmp_path):
    m = Manifest(tmp_path / "manifest.json")
    m.register_batch("ESGC", [
        ("DONE_Zebra.pdf", "h1"),
        ("DONE_Alpha.pdf", "h2"),
    ])
    # batch registration sorts alphabetically (ignoring DONE_)
    assert m.code_for("ESGC", "DONE_Alpha.pdf") == "L01"
    assert m.code_for("ESGC", "DONE_Zebra.pdf") == "L02"

def test_module_codes_are_independent(tmp_path):
    m = Manifest(tmp_path / "manifest.json")
    m.register("ESGC", "a.pdf", "h1")
    m.register("BCB", "b.pdf", "h2")
    assert m.code_for("ESGC", "a.pdf") == "L01"
    assert m.code_for("BCB", "b.pdf") == "L01"

def test_persists_across_instances(tmp_path):
    path = tmp_path / "manifest.json"
    m1 = Manifest(path)
    m1.register("ESGC", "a.pdf", "h1")
    m2 = Manifest(path)
    assert m2.code_for("ESGC", "a.pdf") == "L01"

def test_skip_when_hash_unchanged(tmp_path):
    m = Manifest(tmp_path / "manifest.json")
    m.register("ESGC", "a.pdf", "h1")
    assert m.should_skip_extraction("ESGC", "a.pdf", "h1") is True
    assert m.should_skip_extraction("ESGC", "a.pdf", "h2") is False
