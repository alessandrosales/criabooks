# ADR-0025: Desenvolvimento local com `make dev` (honcho)

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
São três processos (API, worker, Vite).

## Decisão
`make dev` sobe os três via `honcho` e o `Procfile`. Docker Compose só quando chegar a hora do SaaS.

## Consequências
- Basta uv e Node.
