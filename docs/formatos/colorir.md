# Livro de colorir

| | |
|---|---|
| **Tipo (código)** | `coloring_book` |
| **Status** | v2.0 (fase 2, paridade v1) |
| **Grupo de pipeline** | 1. Ilustração por página ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | briefing → identity → outline → pages → cover → review → export |

## Definição
Ilustrações em traço (line art) para o leitor colorir. Subnichos: infantil por faixa etária, adulto antiestresse, mandala, temáticos, cor por número.

## Estrutura
- Folha de rosto, "este livro pertence a", página de teste de cores
- N ilustrações: cada uma no **anverso**, com o verso em branco (`blank_verso`) para a tinta não vazar [prática]
- Créditos/sinopse no fim

## Produção
- Miolo P&B a 300+ DPI, PNG 1-bit ou cinza binarizado [S3]
- Trims comuns: 8,5×11 e 8,5×8,5 [prática]; qualquer trim KDP [S1]
- Sangria 0,125" (KDP) ou 3 mm (gráfica BR); gutter conforme o número de páginas [S1]
- Papel POD fino: peça prova antes [S4]
- Infantil: traço grosso e áreas grandes; adulto: detalhe fino; mandala: simetria radial [prática]

## Geradores
| Origem | O que gera |
|---|---|
| `ai_image` | Página em line art com âncora de estilo + sheets do elenco (receita da v1) |
| `procedural` | Pós-processamento: binarização, limpeza, enquadramento e engrossamento de traço; mandalas por simetria radial (futuro) |
| `llm_text` | Bíblia, roteiro por página, legendas, textos de capa |

## Validadores
- Contornos fechados (teste de flood fill)
- Nenhum cinza ou preenchimento sólido indesejado
- Espessura mínima de traço e área mínima colorível por faixa etária (`line_qa` da v1)
- Nada importante fora da área de segurança
- Carga de leitura da legenda por público (`standards`/`reading` da v1)
- Verso em branco quando `blank_verso`

## Canais de saída
KDP brochura (**não** é low-content [S2]), PDF imprimível (Etsy/Hotmart), gráfica BR (PDF/X)

## Relação com a v1
Toda a v1 é este Tipo: `presets.py` (6 categorias, ~35 estilos), `standards.py`, `story.py`, `identity.py`, `line_art.py`, `line_qa.py`, `caption.py`, `pdf.py`, `cover.py`.

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
