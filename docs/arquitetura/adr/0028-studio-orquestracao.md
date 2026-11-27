# ADR-0028: Módulo `studio` para fluxos que atravessam contextos

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
Gerar uma página de livro de colorir envolve cinco contextos: lê a publicação e o roteiro (`publishing`), a âncora e o elenco (`identity`), chama o provedor (`generation`), limpa o traço e mede a linha (`production`) e grava revisões (`assets`). Pela [ADR-0012](0012-monolito-modular.md) nenhum contexto pode orquestrar os outros importando seus internos, e o plugin de Tipo (`kinds`) não pode alcançar `publishing`.

## Decisão
Os fluxos que atravessam contextos ficam em `book_studio/studio/<tipo>/`, fora dos contextos, no mesmo nível do `bootstrap`:
- `book.py`: monta a visão do livro (`Book`) a partir das camadas `application` e grava cada mudança de volta, uma transação curta por escrita (o worker nunca segura lock do banco enquanto o provedor desenha)
- `pipeline.py`: o pipeline portado da v1 (âncora, design e sheet, página, capa, roteiro, acabamento, QA de traço)
- `jobs.py`: handlers do worker, registrados pelo `bootstrap`
- `api.py`, `export.py`, `reports.py`, `importer.py`

O contrato `studio-uses-application-layers` do import-linter proíbe o `studio` de importar `domain` ou `infrastructure` de qualquer contexto.

## Consequências
- Um Tipo novo com fluxos próprios ganha `studio/<tipo>/`; o que for comum entre Tipos sobe para `studio/` ou para o contexto dono.
- As regras de identidade do colorir (design de personagem, prompts de sheet e âncora) estão no plugin `coloring_book`; o contexto `identity` guarda os dados de forma agnóstica (documentos). A generalização entre Tipos fica para a fase 5 (quadrinhos).
- Transformações de imagem e PDF determinísticas (`line_art`, `line_qa`, `caption`, `pdf`, `cover`) ficam em `production/domain` e são expostas por `production.application.rendering`; só o Ghostscript (processo externo) fica em `infrastructure`.

## Alternativas consideradas
- Orquestração dentro de `publishing`: obrigaria `publishing` a depender de `production` e `generation` e misturaria estrutura editorial com fluxo de geração.
- Handlers dentro do plugin com portas injetadas para cada contexto: muito código de cola sem ganho real de isolamento.
