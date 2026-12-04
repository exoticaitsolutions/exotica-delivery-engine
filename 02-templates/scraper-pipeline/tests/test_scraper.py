"""
Tests for the scraper pipeline.
"""

import pytest
from scraper.scrapers.example_scraper import ExampleScraper


def test_clean_valid_item():
    """clean() returns dict for valid input."""
    scraper = ExampleScraper()
    result = scraper.clean({"title": "Test Title", "url": "https://example.com"})
    assert result is not None
    assert result["title"] == "Test Title"
    assert result["source_url"] == "https://example.com"


def test_clean_skips_empty_title():
    """clean() returns None for items with empty title."""
    scraper = ExampleScraper()
    result = scraper.clean({"title": "", "url": "https://example.com"})
    assert result is None


def test_clean_skips_missing_title():
    """clean() returns None when title key is missing."""
    scraper = ExampleScraper()
    result = scraper.clean({"url": "https://example.com"})
    assert result is None


def test_clean_strips_whitespace():
    """clean() strips leading/trailing whitespace from title."""
    scraper = ExampleScraper()
    result = scraper.clean({"title": "  Padded Title  ", "url": "https://example.com"})
    assert result is not None
    assert result["title"] == "Padded Title"
