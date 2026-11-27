# Tutorial / how-to ("aprenda a desenhar")

| | |
|---|---|
| **Tipo (código)** | `tutorial` |
| **Status** | Roadmap |
| **Grupo de pipeline** | 1. Ilustração por página + procedural (passos) ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | todas |

## Definição
Instrução visual em passos incrementais.

## Estrutura
- Introdução e materiais > projetos > passos (imagem N = N−1 + novo traço destacado) > página de prática [prática]

## Produção
- 8,5×11 ou 8×10, P&B ou cor [S1], 300 DPI [S3]

## Geradores
| Origem | O que gera |
|---|---|
| `ai_image` | Desenho final |
| `procedural` | Decomposição do desenho final em passos progressivos; destaque do traço novo |
| `llm_text` | Texto de cada passo |

## Validadores
- Cada passo só acrescenta (diff monotônico)
- O último passo é idêntico ao final

## Canais de saída
KDP, PDF, Kindle FXL

## Relação com a v1
O pipeline de line art da v1 é a base.

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
