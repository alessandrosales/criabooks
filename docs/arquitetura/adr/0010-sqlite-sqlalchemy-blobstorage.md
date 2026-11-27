# ADR-0010: SQLite + SQLAlchemy + Alembic; binários em BlobStorage

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
A v1 persiste `session.json` e pastas soltas, sem transação nem migração.

## Decisão
**SQLite** via SQLAlchemy 2 + Alembic, com schema já preparado para Postgres (trocar a URL). Binários (imagens, PDFs, referências) fora do banco, atrás da porta `BlobStorage` (`assets/domain/ports.py`): disco local agora, S3/R2 depois.

## Consequências
- Escritas atômicas e consultas reais (biblioteca, filtros).
- Cuidado com recursos exclusivos do SQLite; os testes de integração rodarão também em Postgres antes do SaaS.

## Alternativas consideradas
- Continuar em JSON: sem integridade.
- Postgres já: exige serviço extra para uso pessoal.
