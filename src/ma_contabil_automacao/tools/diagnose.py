from __future__ import annotations

import sys

from ma_contabil_automacao.core.diagnostics import format_diagnostics, has_errors, run_diagnostics
from ma_contabil_automacao.core.settings import load_settings


def main() -> int:
    settings = load_settings()
    items = run_diagnostics(settings)
    print(format_diagnostics(items))
    return 1 if has_errors(items) else 0


if __name__ == "__main__":
    sys.exit(main())
