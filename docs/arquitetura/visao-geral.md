# Arquitetura: visão geral

## Monorepo ([ADR-0006](adr/0006-monorepo.md))
```
book-studio/
├── backend/            Python 3.12 · uv · FastAPI · SQLAlchemy 2 · Alembic
│   ├── src/book_studio/<contexto>/{domain,application,infrastructure,api}
│   ├── src/book_studio/migrations/   Alembic, dentro do pacote (aplicadas ao subir API e worker)
│   └── tests/{unit,contract,integration}
├── frontend/           React Router 8 (SPA) · shadcn/ui (preset b1xnHBN5Q8, base-ui) · Tailwind 4
│   └── app/{routes,features,components,lib,i18n}
├── docs/
├── Makefile            setup · dev · check · api-types
└── Procfile            api · worker · web  (honcho)
```

## Processos em execução (local)

```
 navegador ──HTTP/JSON──▶  API (FastAPI :8000) ──SQL──▶  SQLite  (var/book_studio.db)
    ▲                         │  enfileira Job              ▲
    │ SSE (progresso)         ▼                             │
    └──────────────────  Worker (book-studio-worker) ───────┘
                              │ chama
                              ▼
                 Provedores (codex · openai · gemini)     BlobStorage (var/blobs/)
```

- **API**: valida, persiste e enfileira. Nunca chama provedor de IA dentro da request ([ADR-0011](adr/0011-jobs-no-banco-worker-sse.md)).
- **Worker**: processo separado que consome a fila no banco, executa geradores e grava revisões e blobs.
- **SSE**: `GET /api/jobs/events?publication_id=` transmite cada mudança de job (evento `job`, corpo `JobOut`). Como o worker é outro processo, a API lê as mudanças do banco por polling curto e deduplica pela `version` do job ([ADR-0027](adr/0027-sse-por-polling-do-banco.md)).
- **Banco**: SQLite com `workspace_id` em todas as tabelas raiz, pronto para Postgres ([ADR-0010](adr/0010-sqlite-sqlalchemy-blobstorage.md)).

No modo SaaS, o mesmo desenho troca SQLite por Postgres, o disco por S3/R2 e a fila no banco por Redis/arq, sempre atrás das mesmas portas.

## Fluxo de uma geração de página (colorir)

1. A UI chama `POST /api/publications/{id}/pages/{page_id}/generate`.
2. `publishing.application` confere o estado e pede para `generation.application` enfileirar o `Job(kind="page_image")`.
3. O worker pega o job e pede ao **Tipo** (`kinds`) a receita da página: o template de prompt, a âncora de estilo e os sheets do elenco, que vêm de `identity`.
4. O worker chama `ImageGenerator.generate()` e recebe bytes e a `Provenance`.
5. `production` faz o pós-processamento (line art e QA de traço) e grava a nova `AssetRevision` em `assets`.
6. O bloco da página passa a apontar para a revisão nova; a anterior continua disponível.
7. Os validadores do Tipo rodam, e os `ValidationIssue` aparecem na etapa Revisão.
8. Os eventos SSE `job` atualizam a lista de jobs no cache do TanStack Query; quando um job da publicação termina, a árvore da publicação é recarregada.

## Fluxo de um puzzle (caça-palavras)
1. O briefing gera um job `outline` (LLM produz as listas temáticas, validadas contra dicionário).
2. Cada puzzle é um job `procedural`: o gerador, com a seed, devolve instância e solução, e o solver confere.
3. O renderizador da página de puzzle monta o bloco `puzzle_grid`, e a seção `answer_key` recebe o `answer_grid` correspondente.
4. A exportação passa pelo mesmo `production` do colorir.

## Decisões estruturais
Veja o índice das [ADRs](adr/README.md). As que moldam o código:
- [0003 Núcleo com plugins de Tipo](adr/0003-nucleo-com-plugins-de-tipo.md)
- [0012 Monólito modular por contextos](adr/0012-monolito-modular.md)
- [0013 Contrato de plugin](adr/0013-contrato-de-plugin.md)
- [0023 Revisões e proveniência](adr/0023-revisoes-e-proveniencia.md)
