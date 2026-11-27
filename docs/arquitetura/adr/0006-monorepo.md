# ADR-0006: Monorepo backend + frontend + docs

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
Backend e frontend evoluem juntos (tipos gerados do OpenAPI) e os docs precisam acompanhar o código.

## Decisão
Um repositório com `backend/`, `frontend/` e `docs/`, mais `Makefile` e `Procfile` na raiz. Um só `git`.

## Consequências
- Uma mudança de contrato da API e o ajuste no frontend saem no mesmo commit.
- O `.git` criado pelo template do frontend foi removido.

## Alternativas consideradas
- Dois repositórios: sincronização de contrato manual.
