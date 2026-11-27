# Roadmap

O port da v1 é feito contexto a contexto. Cada fase termina com `make check` verde e uma demo funcionando.

## Fase 0: Fundação ✅ (esta entrega)
- Monorepo `backend/` + `frontend/` + `docs/`; `git init`
- Esqueleto dos 7 contextos com as camadas `domain/application/infrastructure/api`
- Contrato de plugin de Tipo + registry + Tipos `coloring_book`, `word_search` e `crossword` declarados (sem geradores)
- API `/health`, `/api/kinds` e `/api/kinds/{key}/schemas`
- Frontend SPA (React Router + shadcn preset), TanStack Query, `openapi-fetch` e i18n pt-BR
- Documentação de produto, formatos, arquitetura e ADRs

## Fase 1: Núcleo editorial e infraestrutura ✅
- `workspace`: workspace `local` implícito
- `publishing`: Publicação, Seção, Página e Bloco com SQLAlchemy + Alembic (SQLite); CRUD via API
- `assets`: `LocalBlobStorage`, Ativo e Revisão com proveniência
- `generation`: fila de jobs no banco, worker com pausar/continuar/cancelar, progresso por SSE
- Frontend: biblioteca, criação de publicação escolhendo o Tipo, workspace com as etapas e formulário genérico de briefing a partir do JSON Schema
- Página **Sistema** com o job `diagnostics.tick` (testa worker, pausa, cancelamento e SSE de ponta a ponta)
- Fronteiras entre contextos verificadas por `import-linter` (`make lint`); e2e com Playwright (`make e2e`)
- Ficou para a fase 2: upload de arquivos pela UI (a API `POST /api/assets` já existe) e a tela de configurações de provedores

## Fase 2: Livro de colorir (paridade com a v1)
- Portar `processing/line_art.py`, `line_qa.py`, `caption.py` e `typography.py` para `production`
- Portar `print_profile.py`, `layout/pdf.py`, `cover.py` e `pdfx.py` para `production`
- Portar `identity.py`, `brief.py` (bíblia) e character sheets para `identity`
- Portar `presets.py`, `standards.py`, `story.py` e `prompts.py` para o plugin `coloring_book` (prompts viram templates Jinja2)
- Portar `providers/{codex,openai,gemini}` e `auth/codex.py` para `generation`
- Importador v1 → v2 (`book-studio import-v1 <pasta>`)

## Fase 3: Puzzles
- `word_search`: gerador por seed, direções por dificuldade, normalização de acentos, listas temáticas por LLM validadas contra dicionário e gabarito automático
- `crossword` (cruzadas diretas): preenchimento de grade com backtracking em dicionário pt-BR, pistas por LLM validadas e gabarito
- Renderizadores de página de puzzle e solução; tela de pré-visualização e edição da grade

## Fase 4: Seções mistas e livro de atividades
- Seções de Tipos diferentes numa publicação ([ADR-0020](../arquitetura/adr/0020-secoes-tipadas.md))
- Novos Tipos procedurais: labirinto, ligar pontos, sudoku e criptograma

## Fase 5: Motor de quadrinhos
- `manga` (RTL, P&B, retícula), `webtoon` (tira vertical fatiada, Canal de Saída `webtoon_strip`) e `comic` (LTR, cor)
- Grade de painéis, posicionamento de balões por direção de leitura
- Canal de Saída `epub_fxl` com `page-progression-direction`

## Depois
- **Livro convencional** (com ou sem imagens, por `illustration_level`): motor de composição de texto com figuras + `epub_reflow`. Abre caminho para revista e apostila
- Picture book, apostila/workbook, livro-jogo/escape (grafo de seções), tutorial "aprenda a desenhar", planner/journal (low-content), papercraft, revista (diagramação editorial e Série/Edição)
- SaaS: autenticação, Postgres, S3/R2, Redis/arq, Docker Compose e cotas

## Ordem dos Tipos (justificativa)
| Ordem | Tipo | Por quê |
|---|---|---|
| 1 | Colorir | Paridade com a v1; valida o pipeline de imagem |
| 2 | Caça-palavras, cruzadas | Estruturalmente diferentes (procedurais e com gabarito); validam a abstração de Tipo |
| 3 | Atividades | Reaproveita os dois anteriores com seções mistas |
| 4 | Mangá, webtoon, HQ | A v1 já tem presets e layouts de painel; introduz direção de leitura e canal digital |
| 5+ | Livro convencional | Sem imagens, custa só o motor de texto; com imagens, reaproveita o pipeline de imagem da fase 2. Revista e apostila reaproveitam o motor |
| 6+ | Demais | Por demanda |
