# ADRs (Architecture Decision Records)

Formato: contexto → decisão → consequências → alternativas. Status inicial de todas: **Aceita** em 2026-11-27.

| # | Decisão |
|---|---|
| [0001](0001-local-pronto-para-saas.md) | Local e de uma pessoa, pronto para virar SaaS |
| [0002](0002-reescrita-com-port-seletivo.md) | Reescrita com port seletivo e importador da v1 |
| [0003](0003-nucleo-com-plugins-de-tipo.md) | Núcleo editorial comum com plugins de Tipo |
| [0004](0004-escopo-v2-0.md) | Escopo da v2.0: colorir + puzzles |
| [0005](0005-impressao-primeiro.md) | Impressão primeiro, com Canal de Saída abstrato |
| [0006](0006-monorepo.md) | Monorepo backend + frontend + docs |
| [0007](0007-codinome-book-studio.md) | Codinome `book-studio` |
| [0008](0008-provedores-e-portas.md) | Provedores de IA atrás de portas de imagem e texto |
| [0009](0009-idiomas.md) | Idiomas: código em inglês, produto em pt-BR |
| [0010](0010-sqlite-sqlalchemy-blobstorage.md) | SQLite + SQLAlchemy + Alembic; binários em BlobStorage |
| [0011](0011-jobs-no-banco-worker-sse.md) | Jobs persistidos no banco, worker separado, progresso por SSE |
| [0012](0012-monolito-modular.md) | Monólito modular por contextos com camadas |
| [0013](0013-contrato-de-plugin.md) | Contrato de plugin: schemas Pydantic expostos como JSON Schema |
| [0014](0014-workspace-por-etapas.md) | Workspace da publicação com etapas navegáveis |
| [0015](0015-frontend-spa-openapi.md) | Frontend SPA com cliente gerado do OpenAPI |
| [0016](0016-codex-somente-local.md) | Provider `codex` apenas no modo local/pessoal |
| [0017](0017-ferramentas-de-qualidade.md) | Ferramentas de qualidade |
| [0018](0018-estrutura-docs.md) | Estrutura do `docs/` |
| [0019](0019-renomear-pasta.md) | Renomear a pasta do projeto para `book-studio` |
| [0020](0020-secoes-tipadas.md) | Tipo principal + Seções tipadas |
| [0021](0021-cruzadas-diretas-primeiro.md) | Cruzadas diretas (padrão brasileiro) primeiro |
| [0022](0022-regras-caca-palavras.md) | Regras do caça-palavras |
| [0023](0023-revisoes-e-proveniencia.md) | Revisões imutáveis com proveniência |
| [0024](0024-prompts-como-templates.md) | Prompts como templates versionados |
| [0025](0025-dev-local-honcho.md) | Desenvolvimento local com `make dev` (honcho) |
| [0026](0026-entrega-docs-e-esqueleto.md) | Primeira entrega: docs + esqueleto; port em fases |
| [0027](0027-sse-por-polling-do-banco.md) | SSE lê as mudanças de jobs do banco por polling |
| [0028](0028-studio-orquestracao.md) | Módulo `studio` para fluxos que atravessam contextos |
