# ADR-0002: Reescrita com port seletivo e importador da v1

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
A v1 tem pipeline de imagem e impressão maduro, mas `web/app.py` (1.796 linhas), `web/store.py` e `static/app.js` (2.443 linhas) misturam responsabilidades. A persistência é JSON solto em `output/web/<id>/`.

## Decisão
A v2 é uma **reescrita** em nova arquitetura. Os módulos de domínio sólidos da v1 são **portados** (ver [análise da v1](../../v1/analise.md)); `app.py`, `store.py` e o frontend vanilla são **descartados**. Os livros existentes entram por um **importador único** v1 → v2 (`book-studio import-v1`), sem compatibilidade contínua.

## Consequências
- O código portado ganha testes na nova estrutura antes de ser considerado pronto.
- A v1 continua funcionando na pasta própria até a v2 atingir paridade (fase 2).
- O importador lê o formato da v1 uma vez; a v2 não mantém leitores legados.

## Alternativas consideradas
- Refatorar a v1 in-place: arrasta acoplamentos e a persistência em JSON.
- Reescrever do zero sem portar: joga fora o que já foi validado em impressão.
