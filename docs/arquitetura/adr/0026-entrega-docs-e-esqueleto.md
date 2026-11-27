# ADR-0026: Primeira entrega: docs + esqueleto; port em fases

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
Depois do alinhamento, é preciso escolher entre portar tudo de uma vez ou montar a fundação.

## Decisão
Esta entrega traz `git init`, monorepo, `docs/` completo, esqueleto do backend (contextos, contrato e registry de Tipos, API de Tipos, testes) e frontend inicializado com o preset. O port da v1 segue as fases do [roadmap](../../produto/roadmap.md).

## Consequências
- Cada fase termina com `make check` verde.
