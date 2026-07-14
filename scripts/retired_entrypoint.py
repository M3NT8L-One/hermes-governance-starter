#!/usr/bin/env python3
"""Scheduler-safe template for a retired skill-governance entrypoint."""
from __future__ import annotations

import json


def main() -> int:
    print(
        json.dumps(
            {
                "schema_version": "hermes.retired_entrypoint.v1",
                "retired": True,
                "entrypoint": "retired_skill_governance_entrypoint",
                "successor": "skill_steward.py",
                "wakeAgent": False,
                "reason": "retired_entrypoint",
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
