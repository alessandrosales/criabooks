# ADR-0023: Revisões imutáveis com proveniência

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
Na v1, regenerar sobrescreve. A KDP exige declarar conteúdo gerado por IA.

## Decisão
Toda geração (imagem, texto, puzzle) cria uma **AssetRevision imutável**. O bloco aponta para a revisão escolhida; regenerar nunca apaga e dá para voltar. Cada revisão guarda a `Provenance`: provider, modelo, template e versão do prompt, seed, data.

## Consequências
- O armazenamento cresce; uma limpeza de revisões não escolhidas fica como ação explícita.
- A declaração de IA da publicação é calculada a partir das proveniências.
