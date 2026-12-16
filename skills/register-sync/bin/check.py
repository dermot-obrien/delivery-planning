#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Dermot O'Brien
# SPDX-License-Identifier: Apache-2.0
"""Post-install check for register-sync."""
from __future__ import annotations

import os
import sys

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_ROOT, "src"))


def main() -> int:
    if sys.version_info < (3, 11):
        print(f"register-sync: Python 3.11+ required, found {sys.version.split()[0]}", file=sys.stderr)
        return 1
    try:
        import yaml  # noqa: F401
    except ImportError:
        print("register-sync: PyYAML is not installed (run: pip install pyyaml)", file=sys.stderr)
        return 1

    from engine import load_config

    root = os.getcwd()
    try:
        specs, _state_path, warnings = load_config(root)
    except Exception as exc:
        print(f"register-sync: invalid configuration: {exc}", file=sys.stderr)
        return 1

    for w in warnings:
        print(f"register-sync: warning: {w}", file=sys.stderr)

    names = ", ".join(s.name for s in specs)
    if names:
        print(f"register-sync: ok ({names})")
    else:
        print("register-sync: ok (ready; add .register-sync.yaml, change/work-items/ or capacity.yaml)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
