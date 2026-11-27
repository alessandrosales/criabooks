# ADR-0003: Núcleo editorial comum com plugins de Tipo

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
O produto precisa cobrir colorir, puzzles, quadrinhos, revistas, apostilas e mais. A [pesquisa](../../pesquisa/formatos-editoriais.md) mostra que todos compartilham Publicação → Seção → Página → Bloco → Ativo e terminam em Layout → Perfil de Impressão → Canal de Saída.

## Decisão
Um **núcleo genérico** (`publishing`, `identity`, `generation`, `production`, `assets`) e **plugins de Tipo** (`kinds/plugins/<key>`). Cada plugin declara briefing, etapas, geradores, validadores e renderizadores ([contrato](../plugins.md)).

## Consequências
- Capa, elenco, PDF e perfis de impressão são escritos uma vez.
- Um Tipo novo não toca no núcleo, salvo para adicionar capacidade genérica.
- Risco: abstração prematura. Mitigação: o segundo Tipo da v2.0 é estruturalmente diferente ([ADR-0004](0004-escopo-v2-0.md)).

## Alternativas consideradas
- Um app por Tipo: duplicação imediata.
- Núcleo com `if kind == ...`: vira a v1 de novo.
