# M.A. Contabil Automacao

Aplicacao desktop modular para automatizar a conferencia e o envio das guias de INSS e Simples Nacional.

## Etapas do projeto

1. Arquitetura, estrutura de diretorios, classes principais e interface funcional com dados simulados. Concluida.
2. Leitura real das pastas dos clientes e localizacao de PDFs por competencia. Concluida.
3. Integracao com Excel para cadastro de clientes. Concluida.
4. Integracao com Gmail API usando OAuth2. Concluida.

Cada etapa deve ser validada antes do inicio da proxima.

## Como executar

Em ambiente Windows com Python 3.13+:

```powershell
.\scripts\install_windows.ps1
.\scripts\run_windows.ps1
```

Se o PySide6 nao estiver instalado, a aplicacao abre uma interface Tkinter simplificada de desenvolvimento, mantendo o mesmo fluxo simulado.

Para validar:

```powershell
.\scripts\test_windows.ps1
```

Para diagnosticar configuracoes e dependencias:

```powershell
.\scripts\diagnose_windows.ps1
```

Para gerar o modelo da planilha de clientes:

```powershell
.\scripts\create_client_template.ps1
```

Para gerar uma pasta executavel Windows:

```powershell
.\scripts\build_windows.ps1
```

## Arquitetura

- `domain`: entidades e regras puras, como competencia, clientes e documentos.
- `modules/guias_fgts_inss`: caso de uso principal do modulo inicial.
- `integrations`: adaptadores externos, inicialmente simulados.
- `ui`: telas desktop em PySide6 e fallback Tkinter.
- `core`: configuracoes, logging e utilitarios compartilhados.

## Status da Etapa 1

Implementado:

- Conversao de competencia `MM/YYYY` para `MMYYYY`.
- Repositorio de clientes por leitura das pastas da raiz informada.
- Repositorio de clientes por Excel com colunas `Pasta`, `Email` e `Ativo`.
- A coluna `Email` aceita multiplos destinatarios separados por `;` ou `,`.
- Localizador real de documentos em `Departamento Pessoal/INSS/MMYYYY` e `Documentos/SIMPLES NACIONAL/MMYYYY`.
- O FGTS nao participa mais do envio atual.
- Na pasta INSS, considera somente PDF com `GuiaPagamento` no nome.
- Localizador real do DAS em `Documentos/SIMPLES NACIONAL/MMYYYY`.
- Enviador simulado com conferencia obrigatoria.
- Enviador real Gmail API com OAuth2, ativado pelo usuario.
- Grade com pesquisa, filtros, selecao, status visual, visualizar, abrir pasta e enviar.
- Modo Teste com destino informado pelo usuario.
- Persistencia simples da ultima pasta raiz, planilha Excel, competencia e e-mail de teste em `config/app_settings.json`.
- Relatorio final exportavel para Excel.
- Historico estruturado de tentativas de envio em `data/send_history.jsonl`.
- Tela de historico com pesquisa por cliente, competencia ou destino.
- Modelo oficial da planilha de clientes em `outputs/CADASTRO_CLIENTES_MODELO.xlsx`.

Para envio real pelo Gmail, instale as dependencias e informe o `credentials.json` de um OAuth Client ID do tipo Desktop app.
Depois abra `Configuracoes > Gmail` e clique em `Conectar conta Google`. O sistema copia o arquivo OAuth para `config/google_credentials.json` e reutiliza o token nas proximas execucoes.
O remetente sera a conta Google autorizada no navegador durante o OAuth.

Guias detalhados:

- `outputs/GUIA_OPERACIONAL.md`
- `outputs/CHECKLIST_ENTREGA.md`
- `outputs/EMPACOTAMENTO_WINDOWS.md`
