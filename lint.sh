#!/usr/bin/env bash
set -euo pipefail

ruff format furigana tests
ruff check --fix furigana tests
