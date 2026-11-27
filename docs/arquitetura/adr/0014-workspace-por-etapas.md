# ADR-0014: Workspace da publicação com etapas navegáveis

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
A v1 é um wizard de 5 passos fixos, pensado para livro de colorir.

## Decisão
Workspace com as etapas genéricas `briefing → identity → outline → pages → cover → review → export`, navegáveis livremente. O Tipo liga as que usa (puzzles pulam `identity`). A raiz continua sendo a biblioteca.

## Consequências
- `Stage` é um enum do núcleo; um Tipo não inventa etapas, só escolhe.
- A etapa Revisão concentra os `ValidationIssue` de todos os validadores.
