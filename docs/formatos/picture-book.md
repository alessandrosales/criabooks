# Livro ilustrado infantil (picture book)

| | |
|---|---|
| **Tipo (código)** | `picture_book` |
| **Status** | Roadmap |
| **Grupo de pipeline** | 2. Narrativa ilustrada ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | todas |

## Definição
Narrativa curta em que texto e imagem dividem a história, pensada página a página.

## Estrutura
- O padrão é **32 páginas**, em múltiplos de 8 por causa dos cadernos de impressão; 40 também é comum [S14][S15]
- Cerca de 12–14 spreads de história depois do front matter [S15][prática]

## Produção
- Cor, sangria total; trims quadrados (8,5×8,5, 8,25×8,25) ou paisagem (8,25×6) [S1]
- Cor premium na KDP a partir de 24 páginas [S1]
- Digital: EPUB 3 FXL com spreads sintéticos [S13]

## Geradores
| Origem | O que gera |
|---|---|
| `llm_text` | Texto (rima ou prosa), page turns, descrição de cena |
| `ai_image` | Ilustrações com elenco consistente |
| `procedural` | Posição do texto em área livre, spreads |

## Validadores
- Consistência de personagem
- Texto legível sobre a arte
- Nada crítico na dobra
- Vocabulário por idade
- Contagem de páginas em múltiplo de 8

## Canais de saída
KDP brochura e capa dura, IngramSpark, Kindle FXL, Apple Books

## Relação com a v1
Os modos `narrative`, `standards.py` e a bíblia da v1 são a base.

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
