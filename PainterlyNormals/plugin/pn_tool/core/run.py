"""
Command-line entry point for the painterly-normal processor.

Usage:
    python run.py <params.json> <result.json>

The plugin writes the parameters, spawns an interpreter that has NumPy and
Pillow, and reads the result JSON.  Exit code 0 means success.
"""

from __future__ import annotations

import json
import os
import sys
import traceback


def main(argv):
    if len(argv) < 3:
        sys.stderr.write("usage: run.py <params.json> <result.json>\n")
        return 2

    params_path, result_path = argv[1], argv[2]

    # Make ``styles`` and ``processor`` importable regardless of cwd.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    try:
        # utf-8-sig tolerates files written by editors/PowerShell with a BOM.
        with open(params_path, "r", encoding="utf-8-sig") as handle:
            params = json.load(handle)
        import processor  # noqa: WPS433 - local import is intentional
        result = processor.process(params)
    except Exception as error:  # pragma: no cover - surfaced to the UI
        result = {
            "ok": False,
            "error": "{}: {}".format(type(error).__name__, error),
            "trace": traceback.format_exc(),
        }

    try:
        with open(result_path, "w", encoding="utf-8") as handle:
            json.dump(result, handle)
    except Exception:
        traceback.print_exc()
        return 1

    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
