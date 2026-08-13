from __future__ import annotations

import sys
from pathlib import Path

from ma_contabil_automacao.integrations.excel.client_template_exporter import ClientTemplateExporter


def main() -> int:
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("outputs") / "CADASTRO_CLIENTES_MODELO.xlsx"
    created = ClientTemplateExporter().export(output)
    print(created)
    return 0


if __name__ == "__main__":
    sys.exit(main())
