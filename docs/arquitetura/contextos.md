# Contextos do backend

Monólito modular ([ADR-0012](adr/0012-monolito-modular.md)). Cada contexto é um pacote em `backend/src/book_studio/<contexto>/`.

## Camadas (iguais em todo contexto)
| Camada | Contém | Pode importar |
|---|---|---|
| `domain/` | Entidades, value objects, portas (`Protocol`), regras puras. Não faz I/O | stdlib, pydantic, `shared` |
| `application/` | Casos de uso; orquestra domínio e portas; define os DTOs públicos do contexto | o próprio `domain`; `application` de **outros** contextos |
| `infrastructure/` | Adapters das portas: SQLAlchemy, disco, provedores HTTP, worker | o próprio `domain`/`application`; libs externas |
| `api/` | Routers FastAPI e schemas HTTP | o próprio `application` |

**Regra de fronteira:** um contexto **nunca** importa `domain` ou `infrastructure` de outro. A conversa entre contextos passa pela camada `application`. Essa regra é verificada pelo `import-linter` (`backend/.importlinter`, roda no `make lint`).

## Mapa

| Contexto | Responsabilidade | Principais conceitos | Depende de | Origem na v1 |
|---|---|---|---|---|
| `workspace` | Dono, configurações e preferências; contas e cotas no futuro | `Workspace`, `Settings` | — | `output/web/settings.json` |
| `publishing` | Estrutura editorial e seu ciclo de vida | `Publication`, `Section`, `Page`, `Spread`, `Block`, `Outline`, metadados KDP | `kinds`, `assets`, `generation`, `workspace` | `web/store.py`, parte de `models.py` |
| `kinds` | Registry e plugins de Tipo: briefing, etapas, geradores, validadores, renderizadores | `PublicationKind`, `Stage`, `ValidationIssue`, `plugins/*` | `identity`, `generation` (via portas) | `presets.py`, `standards.py`, `story.py`, `prompts.py`, `brief.py` |
| `identity` | Consistência visual e narrativa da publicação | `Style`, `StyleAnchor`, `Character`, `CharacterSheet`, `StoryBible` | `assets`, `generation` | `identity.py`, `web/book_pipeline.py`, `brief.py` (bíblia), `typography.py` |
| `generation` | Portas e adapters de IA, templates de prompt, fila de jobs, worker, SSE | `ImageGenerator`, `TextGenerator`, `Provenance`, `PromptTemplate`, `Job` | `assets` | `providers/*`, `auth/codex.py`, `web/auth_flow.py`, threads do `app.py` |
| `production` | Do conteúdo ao arquivo final | `PrintProfile`, `OutputChannel`, line art, QA de traço, legendas, PDF, capa wrap, PDF/X, `archive` | `publishing`, `assets` | `processing/*`, `layout/*`, `print_profile.py`, `web/line_check.py`, `web/reading.py`, `web/archive.py` |
| `assets` | Armazenamento de binários e revisões imutáveis | `BlobStorage`, `Asset`, `AssetRevision` | — | `fsutil.py` + pastas `raw/`, `pages/`, `previews/` |

`shared/` é o *shared kernel*: nada de regra de negócio e nenhuma dependência de contexto (contrato `shared-kernel` do import-linter). Contém:
- `ids.py` (`WorkspaceId`, `LOCAL_WORKSPACE_ID`, `new_id`) e `clock.py` (`utcnow`)
- `errors.py`: `NotFoundError`, `ConflictError`, `InvalidInputError` (com `Issue`s), mapeados para 404/409/422 em `web/errors.py`
- `clock.py`, `provenance.py`: `Provenance` e `GeneratorSource`. Ficam aqui porque `assets` grava a proveniência e `generation`/`kinds` a produzem, sem que um importe o domínio do outro
- `uow.py` (porta `UnitOfWork`), `db.py` (base declarativa, engine com WAL), `migrations.py`

## Fora dos contextos
| Módulo | Papel |
|---|---|
| `bootstrap.py` | **Composition root**: o único lugar que liga adapters a casos de uso (`Runtime`); instala providers, LLM, conta ChatGPT e registra os jobs dos Tipos |
| `studio/` | Fluxos que atravessam contextos, por Tipo ([ADR-0028](adr/0028-studio-orquestracao.md)): `studio/coloring/` |
| `web/` | Dependências FastAPI compartilhadas (sessão, workspace atual, serviços) e o mapeamento de erros |
| `main.py` | `create_app()`; `openapi.py` exporta o OpenAPI sem servidor (`book-studio-openapi`) |
| `models.py` | Importa os módulos ORM de todos os contextos (Alembic e testes) |
| `migrations/` | Alembic. Gerar: `uv run alembic revision --autogenerate -m "..."`; um teste falha se o modelo mudar sem migração |

## Transações
Cada request recebe uma `Session`. Os serviços de aplicação **commitam explicitamente** pela porta `UnitOfWork`; o que sobrar é descartado ao fim do request. A fila de jobs é exceção: cada operação do `SqlJobStore` é sua própria transação, porque API e worker escrevem nela em paralelo (escrita com versão otimista).

## Dependências permitidas
```
publishing ──▶ kinds ──▶ identity ──▶ generation ──▶ assets
     │            └────────────────────▶ generation
     ├──▶ production ──▶ assets
     └──▶ workspace
```
Ciclos são proibidos. Quando `production` precisa de algo de `publishing` (ex.: a lista de páginas para montar o PDF), ela recebe um DTO de `publishing.application` e não importa o modelo.

## Persistência
- Cada contexto é dono das próprias tabelas, e nenhum faz JOIN com tabela de outro. Para consultar dados alheios, chama o caso de uso do outro contexto. Referências entre contextos (`assets.publication_id`, `jobs.publication_id`, `blocks.revision_id`) são **soft references**, sem chave estrangeira.
- Toda tabela raiz tem `workspace_id`.
- Blobs são endereçados por chave: `{workspace}/{publication}/{asset}/{revision}.{ext}`.
