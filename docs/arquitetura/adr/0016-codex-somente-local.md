# ADR-0016: Provider `codex` apenas no modo local/pessoal

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
O provider `codex` usa a assinatura ChatGPT Plus **da pessoa usuária** por device code. Servir vários usuários com ela infringe termos de uso e esgota a cota.

## Decisão
`codex` fica atrás da flag `BOOK_STUDIO_ENABLE_CODEX_PROVIDER` (ligada por padrão no modo local). No SaaS, só provedores com chave de API (openai, gemini).

## Consequências
- A credencial fica no diretório de config do usuário (modo 0600), nunca no banco.
- Desde 2026-12-04 não há provedor com chave de API no código (ver ADR-0008); o modo SaaS precisa de um antes de existir.
