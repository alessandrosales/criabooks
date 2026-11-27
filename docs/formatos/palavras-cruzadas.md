# Palavras cruzadas

| | |
|---|---|
| **Tipo (código)** | `crossword` |
| **Status** | v2.0 (fase 3): cruzadas diretas; grade numerada depois |
| **Grupo de pipeline** | 4. Gerador + solver ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | briefing → outline → pages → cover → review → export (sem identity) |

## Definição
Grade em que as respostas se cruzam. Dois estilos: **cruzadas diretas** (padrão brasileiro, com pistas dentro das células e setas indicando a direção) e **grade numerada** americana/britânica (casas pretas, pistas numeradas fora da grade).

## Estrutura
- Instruções
- Puzzles numerados por dificuldade
- Gabarito automático

## Produção
- P&B, 8,5×11 ou 6×9; large print opcional [prática]
- Cruzadas diretas: célula de pista com texto pequeno e seta; é preciso validar o tamanho mínimo de fonte impresso

## Geradores
| Origem | O que gera |
|---|---|
| `procedural` | Preenchimento de grade com busca e backtracking num dicionário pt-BR, com seed |
| `llm_text` | Pistas por resposta, validadas (a pista não pode conter a resposta e precisa caber na célula) |
| `ai_image` | Decoração e capa (opcional) |

## Validadores
- **Diretas:** toda célula branca pertence a pelo menos uma palavra; toda palavra tem pista; a pista cabe na célula com a fonte mínima
- **Numerada (futuro):** lado ímpar, simetria rotacional de 180°, mínimo de 3 letras, nenhuma casa sem cruzamento; até 78 palavras com tema e 72 sem, no padrão NYT [S16]
- Todas as respostas estão no dicionário
- Pista não contém a resposta nem a raiz dela
- Gabarito idêntico à instância

## Canais de saída
KDP brochura (não é low-content [S2]), PDF imprimível

## Relação com a v1
Não existe na v1. Decisão de estilo em [ADR-0021](../arquitetura/adr/0021-cruzadas-diretas-primeiro.md).

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
