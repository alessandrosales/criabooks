# ADR-0001: Local e de uma pessoa, pronto para virar SaaS

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
A v1 é uma ferramenta pessoal local. O produto quer crescer para "editora", talvez com outras pessoas e cobrança, mas construir login, billing e cotas agora atrasaria o núcleo.

## Decisão
A v2.0 roda **localmente para uma pessoa**, sem autenticação. Todo agregado raiz tem `workspace_id`; existe um workspace implícito `local` (`shared/ids.py: LOCAL_WORKSPACE_ID`). As portas de infraestrutura (banco, blobs, fila) já são as que um SaaS usaria.

## Consequências
- Virar SaaS = resolver `workspace_id` pela autenticação e trocar adapters; o domínio não é reescrito.
- Custo agora: uma coluna a mais e um filtro em todos os repositórios.
- Fica fora: contas, permissões, billing e cotas.

## Alternativas consideradas
- Ferramenta local pura (sem workspace): mais simples, mas o SaaS viraria reescrita.
- SaaS desde já: atrasa o núcleo com problemas que ainda não existem.
