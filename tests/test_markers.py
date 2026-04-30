from pipeline.markers import replace_auto_zone, extract_personal_zone, AUTO_START, AUTO_END

def test_replaces_content_between_markers():
    existing = f"# Title\n{AUTO_START}\nold content\n{AUTO_END}\n## Personal notes\nmy notes"
    new_auto = "fresh content"
    result = replace_auto_zone(existing, new_auto)
    assert "fresh content" in result
    assert "old content" not in result
    assert "my notes" in result  # preserved

def test_creates_markers_when_missing():
    existing = "# Title\nsome existing content"
    result = replace_auto_zone(existing, "new auto")
    assert AUTO_START in result
    assert AUTO_END in result
    assert "new auto" in result
    assert "some existing content" in result

def test_writes_fresh_file_when_input_empty():
    result = replace_auto_zone("", "new auto")
    assert result.startswith(AUTO_START)
    assert "new auto" in result
    assert AUTO_END in result

def test_preserves_content_outside_markers_verbatim():
    existing = (
        "# Header above markers\n"
        f"{AUTO_START}\nauto stuff\n{AUTO_END}\n"
        "## Personal notes\nline 1\nline 2\n"
    )
    result = replace_auto_zone(existing, "new auto stuff")
    assert "# Header above markers" in result
    assert "## Personal notes\nline 1\nline 2" in result
