# ADR-0021: Cruzadas diretas (padrão brasileiro) primeiro

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
O público brasileiro reconhece as cruzadas diretas (pistas dentro das células, com setas); a grade numerada americana é menos comum aqui.

## Decisão
O Tipo `crossword` implementa primeiro `style=arrow` (diretas). `numbered` é variante posterior no mesmo plugin. A grade é **procedural** (backtracking em dicionário pt-BR, com seed); as pistas vêm do LLM com validação (não contém a resposta, cabe na célula).

## Consequências
- É preciso um dicionário pt-BR com licença compatível.
- O renderizador precisa tratar texto pequeno dentro da célula com tamanho mínimo de impressão.
