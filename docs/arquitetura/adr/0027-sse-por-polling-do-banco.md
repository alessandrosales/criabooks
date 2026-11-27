# ADR-0027: SSE lê as mudanças de jobs do banco por polling

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
A [ADR-0011](0011-jobs-no-banco-worker-sse.md) põe o worker num processo separado e o progresso na UI por SSE. O processo da API não recebe aviso quando o worker grava progresso: não há broker nem `LISTEN/NOTIFY` no SQLite.

## Decisão
O endpoint `GET /api/jobs/events` consulta `jobs.updated_at >= cursor` a cada `BOOK_STUDIO_SSE_POLL_SECONDS` (padrão 1 s), numa thread para não bloquear o event loop. Cada escrita incrementa `jobs.version`; o stream envia cada `(id, version)` uma vez só e relê 1 s antes do cursor para não perder escritas no mesmo instante. A UI aplica os eventos no cache e ignora versões antigas.

## Consequências
- Latência de até 1 s no progresso, aceitável para gerações de segundos a minutos.
- Uma consulta indexada por segundo por aba aberta (`ix_jobs_workspace_updated`).
- No SaaS, a mesma interface troca o polling por Redis pub/sub ou `LISTEN/NOTIFY` do Postgres, sem mudar o contrato do evento.

## Alternativas consideradas
- Worker chamando a API por HTTP para notificar: acopla o worker à API e falha se a API reinicia.
- Polling no frontend: mais tráfego e cada tela reinventa o intervalo.
