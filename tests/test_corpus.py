"""Tests for the public MCP config corpus and scripts/check_corpus.py."""

from __future__ import annotations

import json
from pathlib import Path

from scripts import check_corpus

REPO_ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = REPO_ROOT / "corpus"


def test_corpus_has_readme_and_entries() -> None:
    assert (CORPUS_DIR / "README.md").is_file()
    entries = check_corpus.iter_corpus_entries(CORPUS_DIR)
    assert len(entries) >= 3


def test_check_corpus_passes() -> None:
    code, lines = check_corpus.check_corpus(CORPUS_DIR)
    assert code == 0, "\n".join(lines)
    assert len(lines) == len(check_corpus.iter_corpus_entries(CORPUS_DIR))
    assert all(line.startswith("OK   ") for line in lines)


def test_check_corpus_rejects_missing_license(tmp_path: Path) -> None:
    entry = tmp_path / "claude-code" / "broken"
    entry.mkdir(parents=True)
    (entry / "config.json").write_text('{"mcpServers": {}}', encoding="utf-8")
    (entry / "source.json").write_text(
        json.dumps({"source_url": "https://example.com/mcp.json", "license": ""}),
        encoding="utf-8",
    )
    code, lines = check_corpus.check_corpus(tmp_path)
    assert code == 1
    assert any("missing non-empty 'license'" in line for line in lines)
