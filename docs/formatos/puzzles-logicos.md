# Sudoku, criptograma e outros puzzles lógicos

| | |
|---|---|
| **Tipo (código)** | `sudoku, cryptogram` |
| **Status** | Roadmap (fase 4) |
| **Grupo de pipeline** | 4. Gerador + solver ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | briefing → outline → pages → cover → review → export |

## Definição
Puzzles de lógica gerados por algoritmo, cada um com solução.

## Estrutura
- Instruções > puzzles por dificuldade > soluções no fim

## Produção
- P&B, 8,5×11 ou 6×9; large print [prática]

## Geradores
| Origem | O que gera |
|---|---|
| `procedural` | Sudoku: gera e remove pistas, conferindo com o solver; criptograma: substituição monoalfabética que preserva os espaços (Aristocrat) [S19] |
| `llm_text` | Frases para o criptograma; temas |

## Validadores
- Sudoku com **solução única** (o mínimo comprovado é 17 pistas) [S17]
- Dificuldade medida pelas técnicas humanas que exige; não há padrão aceito [S17]
- Criptograma: nenhuma letra cifra para si mesma [S19]

## Canais de saída
KDP brochura, PDF

## Relação com a v1
Não existe na v1.

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
