# ADR-0004: Escopo da v2.0: colorir + puzzles

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
É preciso validar a abstração de Tipo com dois casos bem diferentes sem explodir o escopo.

## Decisão
A v2.0 entrega **livro de colorir** (paridade com a v1) e **puzzles**: caça-palavras e cruzadas diretas, que são procedurais e têm gabarito. Mangá e manhwa vêm logo depois (a v1 já tem presets). Os demais ficam documentados em [formatos](../../formatos/README.md) e no [roadmap](../../produto/roadmap.md).

## Consequências
- Os puzzles forçam o núcleo a suportar geradores procedurais, seed e seção de gabarito desde já.
- O colorir força identidade visual, IA de imagem e pós-processamento.

## Alternativas consideradas
- Só colorir: não testa a abstração.
- Colorir + mangá: dois casos parecidos (ambos IA-img com elenco).
