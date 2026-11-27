# HQ / graphic novel ocidental

| | |
|---|---|
| **Tipo (código)** | `comic` |
| **Status** | Roadmap (fase 5) |
| **Grupo de pipeline** | 3. Motor de quadrinhos ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | todas |

## Definição
Quadrinho paginado lido da esquerda para a direita: edição periódica ou álbum/GN.

## Estrutura
- Edição de 22–32 páginas ou GN com mais de 64; página > painel > balão/legenda [prática]

## Produção
- Comic book EUA ~6,625×10,25" [prática]; na KDP os mais próximos são 7×10 e 6,69×9,61 [S1]
- Cor, sangria, 300 DPI [S1][S3]

## Geradores
| Origem | O que gera |
|---|---|
| `llm_text` | Roteiro e diálogo |
| `ai_image` | Painéis |
| `procedural` | Painéis e balões LTR |

## Validadores
- Fluxo de leitura em Z
- Letreiramento legível
- Cores dentro do gamut CMYK

## Canais de saída
KDP, IngramSpark, Kindle/comiXology, PDF

## Relação com a v1
—

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
