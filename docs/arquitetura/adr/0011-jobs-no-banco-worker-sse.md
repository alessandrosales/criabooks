# ADR-0011: Jobs persistidos no banco, worker separado, progresso por SSE

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
Gerações levam de segundos a minutos. Na v1 elas rodam em threads dentro do processo HTTP; reiniciar o servidor perde o trabalho.

## Decisão
Jobs persistidos numa tabela, consumidos por um **processo worker** separado (`book-studio-worker`) atrás da porta `JobQueue`. Estados: `queued, running, paused, succeeded, failed, cancelled`, com pausar, continuar e cancelar. Progresso vai para a UI por **SSE**. Redis/arq ou Celery só no SaaS.

## Consequências
- Reiniciar a API não perde jobs.
- O worker precisa de lock otimista (SQLite: `UPDATE ... WHERE status='queued'`).

## Alternativas consideradas
- Threads in-process: frágil.
- Celery/Redis agora: infraestrutura demais para uso local.
