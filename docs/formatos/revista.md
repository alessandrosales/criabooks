# Revista / magazine

| | |
|---|---|
| **Tipo (código)** | `magazine` |
| **Status** | Roadmap |
| **Grupo de pipeline** | 6. Diagramação editorial + 5. Template repetido ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | todas + Série/Edição |

## Definição
Publicação periódica com seções fixas e matérias variáveis.

## Estrutura
- **Front of book** (capa, sumário, carta do editor), **feature well** (matérias principais), **back of book** (colunas, resenhas, puzzles) [S22]
- Grade de 3 colunas como padrão, 4 em FOB/BOB e 2 nas features; folio com nome e data em cada página; expediente [S22]
- Miolo em múltiplo de 4 (lombada canoa) [prática]

## Produção
- A4, 8,5×11 ou ~20,2×26,6 cm [prática]; couché, 300 DPI, sangria 3 mm [S10]

## Geradores
| Origem | O que gera |
|---|---|
| `llm_text` | Pauta, matérias, títulos, olhos, legendas |
| `ai_image` | Ilustrações e capa |
| `procedural` | Grade modular, fluxo de texto entre colunas e páginas (o caso mais exigente de layout) |

## Validadores
- Seções iguais entre edições (template)
- Sem viúvas e órfãs
- Hierarquia tipográfica
- Checagem de fatos (humana)

## Canais de saída
PDF digital, gráfica (canoa), KDP 8,5×11

## Relação com a v1
—

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
