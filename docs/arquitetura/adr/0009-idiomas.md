# ADR-0009: Idiomas: código em inglês, produto em pt-BR

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
A v1 mistura português e inglês em identificadores e textos.

## Decisão
Código, identificadores e commits em **inglês**. UI e docs em **pt-BR**, com i18n (`react-i18next`) desde já. O idioma do **conteúdo gerado** é campo da Publicação (`language`), independente da UI.

## Consequências
- Toda string visível passa por `t()`.
- Listas de palavras e dicionários são por idioma de conteúdo.
