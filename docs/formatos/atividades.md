# Livro de atividades

| | |
|---|---|
| **Tipo (código)** | `activity_book` |
| **Status** | Roadmap (fase 4) |
| **Grupo de pipeline** | 1 + 4 (ilustração + gerador/solver), seções mistas ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | todas |

## Definição
Coletânea mista para crianças: colorir, labirintos, ligar pontos, jogo dos 7 erros, caça-palavras, recortar e colar. É o caso de uso típico das **Seções tipadas** ([ADR-0020](../arquitetura/adr/0020-secoes-tipadas.md)).

## Estrutura
- Seções por tipo de atividade ou por tema
- Instruções curtas por página
- Gabarito (labirintos, diferenças)

## Produção
- 8,5×11, P&B ou cor [S1]
- Páginas de recorte impressas só de um lado, com linha tracejada [prática]

## Geradores
| Origem | O que gera |
|---|---|
| `procedural` | Labirintos por spanning tree aleatória: o recursive backtracker dá corredores longos e o Kruskal dá muitos becos [S18]; ligar pontos por amostragem de contorno; 7 erros por diff controlado |
| `ai_image` | Ilustração base |
| `llm_text` | Instruções e temas |

## Validadores
- Labirinto perfeito: um único caminho e nenhuma região isolada [S18]
- Pontos numerados sem sobreposição
- Nível adequado à idade; gabarito correto

## Canais de saída
KDP (atividade não é low-content [S2]), PDF imprimível

## Relação com a v1
Reaproveita os validadores de traço da v1 nas páginas de colorir.

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
