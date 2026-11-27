# ADR-0017: Ferramentas de qualidade

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
A v1 tinha ruff, mypy e pytest, mas nada no frontend.

## Decisão
Backend: **ruff**, **mypy strict** (plugin pydantic), **pytest** (unit, contract, integration). Frontend: **Biome** (lint e format; substitui o Prettier do template), **Vitest**, **Playwright** para fluxos principais (fase 1). `pre-commit` na raiz e `sonar-check` nos arquivos alterados.

## Consequências
- `make check` é o gate local.

## Alternativas consideradas
- ESLint + Prettier: duas ferramentas e mais configuração.
