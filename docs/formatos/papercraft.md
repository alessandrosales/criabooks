# Recortes / papercraft / paper dolls

| | |
|---|---|
| **Tipo (código)** | `papercraft` |
| **Status** | Roadmap |
| **Grupo de pipeline** | 4. Gerador (planificação) + 1. Ilustração ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | todas |

## Definição
Moldes para recortar, dobrar e colar: objetos 3D, bonecas com roupas, cenários.

## Estrutura
- Instruções > folhas de molde (corte = linha sólida, dobra = tracejada, abas de cola) > montagem passo a passo [prática]

## Produção
- O papel POD (50–71 lb) não serve bem para 3D [S4]; prefira **PDF imprimível** em cartão ≥ 180 g/m² [prática]
- Impressão de um só lado [prática]

## Geradores
| Origem | O que gera |
|---|---|
| `procedural` | Planificação de malha 3D (unfolding), abas, marcas de dobra (parte crítica) |
| `ai_image` | Texturas e estampas |
| `llm_text` | Instruções |

## Validadores
- A planificação fecha sem sobreposição
- Abas nas arestas certas
- As peças cabem na folha com a margem de impressora caseira

## Canais de saída
PDF imprimível (principal), gráfica

## Relação com a v1
—

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
