# ADR-0015: Frontend SPA com cliente gerado do OpenAPI

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
O template React Router vem com SSR. A API é o backend Python e não há SEO a atender.

## Decisão
React Router em **modo SPA** (`ssr: false`). Tipos gerados do OpenAPI do FastAPI (`openapi-typescript`) e cliente `openapi-fetch`; **TanStack Query** para cache e mutations; `react-i18next`.

## Consequências
- Sem servidor Node em produção: o build é estático.
- SSR pode voltar se houver páginas públicas (marketing) no SaaS.

## Alternativas consideradas
- SSR: um servidor a mais sem ganho agora.
