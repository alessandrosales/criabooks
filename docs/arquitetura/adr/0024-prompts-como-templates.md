# ADR-0024: Prompts como templates versionados

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
Na v1, os prompts estão espalhados em strings em `prompts.py` e `story.py`.

## Decisão
Prompts viram **templates Jinja2** em arquivos por Tipo (`kinds/plugins/<key>/prompts/*.j2`) com versão declarada. A versão entra na proveniência.

## Consequências
- Dá para evoluir e testar prompts (snapshot do prompt renderizado) sem mexer em lógica.
- Comparar resultados entre versões de prompt passa a ser possível.
