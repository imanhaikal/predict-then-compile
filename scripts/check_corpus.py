"""Validate every MCP config entry under corpus/.

Checks that each entry directory has a source.json with non-empty source_url
and license, parses the config file as JSON or JSONC, and runs the same
loading and audit logic used by `predict-then-compile audit-mcp`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from predict_then_compile.audit_mcp import _load_jsonc, assess, servers_in  # noqa: E402
from predict_then_compile.hooks import DEFAULT_HOOK_POLICY, load_hook_policy  # noqa: E402

CORPUS_DIR = REPO_ROOT / "corpus"


def iter_corpus_entries(corpus_dir: Path = CORPUS_DIR) -> list[Path]:
    """Return sorted entry directories containing source.json."""
    return sorted(p.parent for p in corpus_dir.glob("*/*/source.json"))


def check_entry(entry_dir: Path, compiler: Any) -> tuple[bool, str]:
    """Validate a single corpus entry and return (ok, summary_line)."""
    rel = entry_dir.relative_to(entry_dir.parent.parent)
    source_path = entry_dir / "source.json"
    config_path = entry_dir / "config.json"

    if not config_path.is_file():
        return False, f"FAIL {rel}: missing config.json"

    try:
        meta = json.loads(source_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return False, f"FAIL {rel}: invalid source.json ({exc})"

    if not isinstance(meta, dict):
        return False, f"FAIL {rel}: source.json must be a JSON object"

    for field in ("source_url", "license"):
        val = meta.get(field)
        if not isinstance(val, str) or not val.strip():
            return False, f"FAIL {rel}: source.json missing non-empty '{field}'"

    try:
        cfg = _load_jsonc(config_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return False, f"FAIL {rel}: cannot parse config.json ({exc})"

    if not isinstance(cfg, dict):
        return False, f"FAIL {rel}: config.json top level is not a JSON object"

    try:
        entries = servers_in(cfg)
        decisions: dict[str, int] = {}
        for name, server, _project in entries:
            if not isinstance(server, dict):
                continue
            record, _notes = assess(name, server)
            result = compiler.compile(**record)
            decisions[result.intervention] = decisions.get(result.intervention, 0) + 1
    except Exception as exc:
        return False, f"FAIL {rel}: audit crashed ({type(exc).__name__}: {exc})"

    summary = ", ".join(f"{k}={v}" for k, v in sorted(decisions.items())) or "no servers"
    return True, f"OK   {rel}: {len(entries)} server(s) [{summary}]"


def check_corpus(corpus_dir: Path = CORPUS_DIR) -> tuple[int, list[str]]:
    """Run checks on all corpus entries and return (exit_code, output_lines)."""
    entries = iter_corpus_entries(corpus_dir)
    if not entries:
        return 1, [f"FAIL: no corpus entries found under {corpus_dir}"]

    compiler = load_hook_policy(DEFAULT_HOOK_POLICY)
    lines: list[str] = []
    failed = False
    for entry_dir in entries:
        ok, line = check_entry(entry_dir, compiler)
        lines.append(line)
        if not ok:
            failed = True
    return (1 if failed else 0), lines


def main() -> int:
    code, lines = check_corpus()
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
