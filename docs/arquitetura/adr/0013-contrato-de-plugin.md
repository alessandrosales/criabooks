# ADR-0013: Contrato de plugin: schemas Pydantic expostos como JSON Schema

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
Cada Tipo tem briefing e configurações diferentes; escrever um formulário à mão por Tipo não escala.

## Decisão
Cada Tipo declara `briefing_schema` e `settings_schema` em Pydantic. A API expõe ambos como JSON Schema (`GET /api/kinds/{key}/schemas`). O frontend tem um **renderizador genérico** de formulário; telas específicas só onde o genérico não serve (editor de grade de cruzadas). Testes de contrato rodam contra todos os Tipos.

## Consequências
- Um campo novo no briefing aparece na UI sem código de frontend.
- O JSON Schema precisa de anotações de UI (`json_schema_extra`) para ordem e widgets.
