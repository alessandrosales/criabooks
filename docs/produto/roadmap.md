# Roadmap

Legenda: ✅ feito · ⏳ em andamento · ⬜ a fazer. Atualizado em 27/11/2026.

Testes, e2e e Sonar ficam para uma rodada própria depois que todas as fases estiverem implementadas (decisão de 27/11/2026). Até lá, cada fase só precisa compilar, passar no typecheck e rodar.

## Fase 0: Fundação ✅
- [x] Monorepo `backend/` + `frontend/` + `docs/`; `git init`
- [x] Esqueleto dos 7 contextos com as camadas `domain/application/infrastructure/api`
- [x] Contrato de plugin de Tipo + registry + Tipos `coloring_book`, `word_search` e `crossword` declarados
- [x] API `/health`, `/api/kinds` e `/api/kinds/{key}/schemas`
- [x] Frontend SPA (React Router + shadcn preset), TanStack Query, `openapi-fetch` e i18n pt-BR
- [x] Documentação de produto, formatos, arquitetura e ADRs

## Fase 1: Núcleo editorial e infraestrutura ✅
- [x] `workspace`: workspace `local` implícito
- [x] `publishing`: Publicação, Seção, Página e Bloco com SQLAlchemy + Alembic (SQLite); CRUD via API
- [x] `assets`: `LocalBlobStorage`, Ativo e Revisão com proveniência; upload via API
- [x] `generation`: fila de jobs no banco, worker com pausar/continuar/cancelar, progresso por SSE
- [x] Frontend: biblioteca, nova publicação, workspace com as etapas, formulário genérico de briefing; layout em tela cheia com sidebar shadcn
- [x] Página **Sistema** com o job de diagnóstico
- [x] Fronteiras entre contextos verificadas por `import-linter`
- [x] Tela de configurações de provedores (entregue na fase 2)
- [ ] Upload genérico de arquivos pela UI (hoje só referência de personagem e âncora têm upload)

## Fase 2: Livro de colorir (paridade com a v1) ⏳
Núcleo:
- [x] `production`: line art, QA de traço, legendas, perfil de impressão, PDF de miolo, capa wrap e PDF/X
- [x] `generation`: providers codex, openai e gemini; login do ChatGPT por device code; fachadas `llm` e `images`
- [x] `identity`: bíblia, história, elenco (design + character sheet) e âncora de estilo por publicação
- [x] Plugin `coloring_book`: presets, padrões editoriais, briefing/bíblia, roteiro, prompts, layout e tipografia portados da v1
- [x] `studio/coloring` ([ADR-0028](../arquitetura/adr/0028-studio-orquestracao.md)): pipeline, 10 jobs no worker, relatórios de leitura e traço, preflight
- [x] Frontend: etapas Identidade, Roteiro, Páginas, Capa, Revisão e Exportação; piloto automático; Configurações com ChatGPT
- [x] Provedor e modelo de IA globais (por workspace), no rodapé da sidebar com a conexão da assinatura ChatGPT; saíram das configurações de cada livro
- [x] Importador `book-studio-import-v1`
- [ ] Commit da fase 2

Complementos da v1 ainda não portados:
- [ ] Prompts como templates Jinja2 ([ADR-0024](../arquitetura/adr/0024-prompts-como-templates.md)); hoje são as strings da v1, em Python
- [x] Páginas extras e logo da editora (padrão KDP, todos os Tipos): copyright, boas-vindas, agradecimento com pedido de avaliação e QR, "mais livros" e sobre o autor/editora; textos fixos em en/pt/es/fr/it/de/ja; fontes TTF incorporadas a todo PDF
- [ ] Ilustração pequena nas páginas de boas-vindas e agradecimento (a IA já descreve; falta gerar)
- [ ] Presets personalizados
- [ ] Elenco global reutilizável entre livros
- [ ] Detecção de fonte por imagem de referência (módulo portado, falta API e tela)
- [x] Sugestões no briefing (premissas e campos por LLM)
- [ ] Inserção de página contextual por LLM
- [x] Exportar e importar um exemplar (`.zip` por livro, com estrutura, configurações, identidade e todas as revisões; importação atômica e com IDs novos)
- [ ] Backup do workspace inteiro (todos os livros num arquivo só)

## Fase 3: Puzzles ✅
- [x] `word_search`: gerador por seed, direções por dificuldade, normalização de acentos, listas temáticas por LLM validadas contra dicionário, gabarito automático
- [x] `crossword` (cruzadas diretas): grade por backtracking em dicionário pt-BR, pistas por LLM validadas, gabarito
- [x] Renderizadores de página de puzzle e de solução; pré-visualização e edição da grade

## Fase 4: Seções mistas e livro de atividades ✅
- [x] Seções de Tipos diferentes numa publicação, com UI ([ADR-0020](../arquitetura/adr/0020-secoes-tipadas.md)); o modelo de dados já suporta
- [x] Novos Tipos procedurais: labirinto, ligar pontos, sudoku e criptograma

## Fase 5: Motor de quadrinhos ✅
- [x] `manga` (RTL, P&B, retícula), `webtoon` (tira vertical, Canal de Saída `webtoon_strip`) e `comic` (LTR, cor)
- [x] Grade de painéis, balões por direção de leitura
- [x] Canal de Saída `epub_fxl`
- [x] Generalizar as regras de identidade (hoje no plugin de colorir) para os Tipos ilustrados

## Depois ⏳
- [x] **Livro convencional** (`prose_book`, com ou sem imagens): motor de composição de texto com figuras + `epub_reflow`
- [x] Picture book, apostila/workbook, livro-jogo/escape, tutorial, planner/journal, papercraft, revista (primeira versão: livro ilustrado no motor de quadrinhos; apostila, livro-jogo, tutorial e revista no de prosa; planner e papercraft como páginas procedurais)
- [x] Todos os Tipos seguem o fluxo Briefing → Guia → Páginas (edição + revisão por IA) → Exportação
- [ ] SaaS: autenticação, Postgres, S3/R2, Redis/arq, Docker Compose e cotas

## Rodada de testes e qualidade ⏳
- [x] Atualizar os testes existentes (`tests/integration/test_jobs.py` quebrou com o campo `pdfx` do `Runtime`)
- [x] Testes dos Tipos novos (puzzles, atividades, quadrinhos, EPUB FXL/reflow e livro convencional)
- [ ] e2e Playwright dos fluxos principais
- [ ] `sonar-check` com relatório de cobertura

## Ordem dos Tipos (justificativa)
| Ordem | Tipo | Por quê |
|---|---|---|
| 1 | Colorir | Paridade com a v1; valida o pipeline de imagem |
| 2 | Caça-palavras, cruzadas | Estruturalmente diferentes (procedurais e com gabarito); validam a abstração de Tipo |
| 3 | Atividades | Reaproveita os dois anteriores com seções mistas |
| 4 | Mangá, webtoon, HQ | A v1 já tem presets e layouts de painel; introduz direção de leitura e canal digital |
| 5+ | Livro convencional | Sem imagens, custa só o motor de texto; com imagens, reaproveita o pipeline de imagem da fase 2. Revista e apostila reaproveitam o motor |
| 6+ | Demais | Por demanda |
