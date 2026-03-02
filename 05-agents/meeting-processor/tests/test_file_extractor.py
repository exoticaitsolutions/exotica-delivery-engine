"""Tests for file text extraction."""
import pytest
from app.services.file_extractor import extract_text_from_file, _extract_txt


def test_extract_txt_utf8():
    content = "Meeting notes\n\nAttendees: Rohit, Alice"
    result = extract_text_from_file("notes.txt", content.encode("utf-8"))
    assert "Meeting notes" in result
    assert "Rohit" in result


def test_extract_txt_latin1():
    content = "caf\xe9 discussion"
    result = extract_text_from_file("notes.txt", content.encode("latin-1"))
    assert "caf" in result


def test_unsupported_format():
    with pytest.raises(ValueError, match="Unsupported"):
        extract_text_from_file("notes.xlsx", b"binary data")


def test_extract_txt_strips_nothing():
    content = "Line 1\nLine 2\nLine 3"
    result = _extract_txt(content.encode())
    assert result == content
