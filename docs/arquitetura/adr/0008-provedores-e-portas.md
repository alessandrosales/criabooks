# ADR-0008: Provedores de IA atrás de portas de imagem e texto

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
A v1 tem 5 provedores de imagem (codex, openai, gemini, replicate, local) e usa LLM para roteiro e bíblia sem uma porta própria.

## Decisão
Duas portas em `generation/domain/ports.py`: `ImageGenerator` e `TextGenerator`, ambas retornando `Provenance`. A v2.0 traz adapters **codex, openai e gemini**. Replicate e local (diffusers) voltam como adapters se fizerem falta.

## Consequências
- Menos dependências pesadas (torch/diffusers saem).
- Pistas de cruzadas, listas de palavras e roteiros usam a mesma porta de texto.

## Atualização (2026-12-04)
Os adapters `openai` e `gemini` foram removidos: por agora só o `codex` (assinatura ChatGPT) é usado. As portas continuam, então um provedor novo entra como adapter.

## Alternativas consideradas
- Portar os 5: custo de manutenção sem uso comprovado.
