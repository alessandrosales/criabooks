# Livro-jogo (escolha sua aventura, desafios, escape book)

| | |
|---|---|
| **Tipo (código)** | `gamebook` |
| **Status** | Roadmap |
| **Grupo de pipeline** | 2. Narrativa ilustrada + 4. Gerador (grafo) ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | todas |

## Definição
Narrativa não linear em que o leitor escolhe o caminho; pode ter regras, dados e puzzles. Na v2, "jogos" são estes livros impressos, não jogos interativos ([ADR-0005](../arquitetura/adr/0005-impressao-primeiro.md)).

## Estrutura
- **Gamebook clássico:** cerca de 400 seções numeradas, atributos, dados, inventário [S20]
- **CYOA:** grafo com vários finais [prática]
- **Escape book:** história + puzzles; cada resposta leva ao próximo trecho; às vezes é preciso recortar ou dobrar [S21]

## Produção
- 5,5×8,5 ou 6×9 P&B (gamebook) [prática]; escape colorido [S21]

## Geradores
| Origem | O que gera |
|---|---|
| `procedural` | Grafo de seções (alcançabilidade, ciclos controlados), embaralhar a numeração, balanceamento de combate por Monte Carlo |
| `llm_text` | Texto das seções e enigmas |
| `ai_image` | Cenas e pistas visuais |

## Validadores
- Todo nó alcançável e todo caminho termina
- Referências "vá para X" corretas
- Pelo menos uma rota vencível
- Puzzle com solução única e justa

## Canais de saída
KDP, PDF, EPUB com links internos [prática]

## Relação com a v1
—

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
