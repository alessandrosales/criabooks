# ADR-0012: Monólito modular por contextos com camadas

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
Separar responsabilidades é o objetivo central da v2.

## Decisão
Sete contextos (`workspace`, `publishing`, `kinds`, `identity`, `generation`, `production`, `assets`), cada um em `domain/application/infrastructure/api`. Contextos conversam **só** pela camada `application`. Detalhes em [contextos](../contextos.md).

## Consequências
- A fronteira vira teste com `import-linter` na fase 1.
- Um só deploy e um só processo de API.

## Alternativas consideradas
- Microserviços: custo operacional sem benefício nesta escala.
- Camadas globais (`models/`, `services/`): não separa domínios.
