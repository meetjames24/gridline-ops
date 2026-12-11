#!/usr/bin/env python3
"""Backwards-compatible entrypoint delegating to gridline.py."""

from __future__ import annotations

import gridline

if __name__ == "__main__":
    raise SystemExit(gridline.main())
