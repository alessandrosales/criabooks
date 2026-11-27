# Caça-palavras

| | |
|---|---|
| **Tipo (código)** | `word_search` |
| **Status** | v2.0 (fase 3) |
| **Grupo de pipeline** | 4. Gerador + solver ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | briefing → outline → pages → cover → review → export (sem identity) |

## Definição
Grade N×N com palavras escondidas em direções configuráveis; o leitor encontra a lista de palavras exibida ao lado.

## Estrutura
- Instruções
- Puzzles numerados, agrupados por tema ou dificuldade
- **Gabarito** gerado automaticamente numa seção `answer_key` no fim ([ADR-0022](../arquitetura/adr/0022-regras-caca-palavras.md))

## Produção
- P&B, 8,5×11 ou 6×9 [prática]
- Large print (fonte grande, grade menor) para o público 60+ [prática]
- 1 ou 2 puzzles por página conforme o trim

## Geradores
| Origem | O que gera |
|---|---|
| `llm_text` | Lista temática de palavras por idioma, validada contra dicionário |
| `procedural` | Posicionamento com seed; direções por dificuldade (fácil: → ↓; médio: + diagonais; difícil: + invertidas); preenchimento aleatório |
| `ai_image` | Só decoração e capa (opcional) |

## Validadores
- Toda palavra da lista aparece exatamente uma vez
- Nenhum palavrão formado por acaso no preenchimento (lista de bloqueio por idioma) [prática]
- Normalização de acentos coerente com a lista exibida (`AÇÃO` → `ACAO` quando `strip_accents`)
- Mesma seed + mesmo briefing = mesma grade
- Gabarito idêntico à instância impressa

## Canais de saída
KDP brochura (**não** é low-content [S2]), PDF imprimível

## Relação com a v1
Não existe na v1.

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
