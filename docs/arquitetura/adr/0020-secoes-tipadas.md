# ADR-0020: Tipo principal + Seções tipadas

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
Livros de atividades e revistas misturam conteúdos (colorir + labirinto + caça-palavras).

## Decisão
A Publicação tem um **Tipo principal** (padrões, etapas, perfil de impressão) e cada **Seção** tem seu próprio Tipo, que por padrão é o principal. Seções também têm papel: `front_matter`, `body`, `answer_key`, `back_matter`.

## Consequências
- O gabarito é uma seção `answer_key` gerada automaticamente.
- A UI de seções mistas entra na fase 4; o modelo já nasce pronto.

## Alternativas consideradas
- Um Tipo por publicação: inviabiliza livros de atividades.
