#!/usr/bin/env python3
# Copyright (c) 2026 Keith Crawford
# SPDX-License-Identifier: MIT
"""Say whether the household disaster plan prompt still matches its master copy on arwx.info.

The prompt holds safety rules, so an old copy matters. Needs the network, so it is not one of the
tests: run it by hand before a release. If it fails, copy the master text into the fenced block.
"""
import re
import sys
import urllib.request
from pathlib import Path

COPY = Path(__file__).resolve().parent.parent / "prompts" / "household-disaster-plan.md"
MASTER = "https://raw.githubusercontent.com/tsudo/arwx.info/main/src/content/plan-prompt.md"

with urllib.request.urlopen(MASTER, timeout=30) as answer:
    master = answer.read().decode("utf-8")
block = re.search(r"\n## Prompt\n\n```text\n(.+\n)```\n$", COPY.read_text(encoding="utf-8"), re.S)
if not block or block[1] != master:
    sys.exit(f"{COPY.name} differs from {MASTER}")
print(f"{COPY.name} matches the master copy")
