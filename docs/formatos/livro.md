# Livro convencional

| | |
|---|---|
| **Tipo (código)** | `prose_book` |
| **Status** | Roadmap |
| **Grupo de pipeline** | 6. Diagramação editorial; com imagens, + 1. Ilustração por página ou 2. Narrativa ilustrada ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | ltr |
| **Etapas** | briefing → outline → pages → cover → review → export; `identity` entra quando há ilustração com estilo ou personagens recorrentes |

## Definição
Livro organizado em capítulos em que o texto conduz a leitura. Cobre ficção (romance, conto, novela, poesia) e não ficção (ensaio, biografia, autoajuda, negócios, técnico, receitas, viagem). **Pode ou não ter imagens**, e esse nível é uma configuração do livro, não um Tipo diferente.

## Nível de ilustração (`illustration_level`)
| Nível | Exemplo | Imagens no miolo | `identity` |
|---|---|---|---|
| `none` | Romance, ensaio | Nenhuma (só capa) | Não |
| `ornamental` | Romance com vinhetas | Aberturas de capítulo, vinhetas, separadores de cena | Estilo só |
| `spot` | Romance juvenil ilustrado | Ilustrações pontuais ao longo do texto | Estilo + elenco |
| `figures` | Técnico, didático, biografia | Figuras, fotos, diagramas, gráficos e tabelas com legenda e numeração | Opcional (estilo) |
| `rich` | Receitas, viagem, arte | Imagem em quase todo spread, inclusive página inteira e sangria | Estilo (+ elenco se houver) |

Acima de `rich`, em que a imagem conduz a história, o formato certo é o [picture book](picture-book.md) ou o [quadrinho](hq.md).

## Estrutura
- **Pré-textuais (front matter)** [prática]: falsa folha de rosto, folha de rosto, página de créditos (ficha catalográfica, ISBN, copyright), dedicatória, epígrafe, sumário, **lista de figuras e de tabelas** (quando `figures`), prefácio/apresentação
- **Miolo:** partes (opcional) > capítulos > seções/cenas. Capítulo novo em página ímpar (recto), com a página anterior em branco se for preciso [prática]
- **Blocos de imagem no miolo:**
  - `figure`: imagem no fluxo do texto, com legenda, numeração e crédito
  - `plate`: imagem de página inteira, com ou sem sangria
  - `chapter_opener`: arte de abertura de capítulo
  - `ornament`: vinheta ou separador
  - `insert`: caderno de imagens (ex.: fotos de biografia agrupadas no meio do livro, impressas em papel diferente na gráfica) [prática]
- **Pós-textuais (back matter)** [prática]: posfácio, agradecimentos, notas, referências/bibliografia, glossário, índice remissivo, **créditos de imagem**, "sobre o autor"
- No Brasil, a **ficha catalográfica** (CIP) é feita por bibliotecário com CRB [prática]

## Produção
- **Impresso:** trims KDP mais usados são 5×8, 5,25×8, 5,5×8,5 e 6×9 para texto corrido, e 7×10 e 8×10 para livros com muitas figuras [S1]. Nas gráficas BR, 14×21 cm e 16×23 cm [prática]
- **Sangria:** dispensada em `none`, `ornamental`, `spot` e `figures`, com imagem dentro das margens. Em `rich`, uma imagem que encosta no corte exige sangria. Na KDP, a escolha de sangria vale para o **arquivo inteiro** [S1], então o perfil de impressão é decidido no nível do livro
- **Cor:** na KDP, o tipo de tinta é escolhido para o livro inteiro [S4]. Uma única foto colorida obriga o livro todo a ser impresso em cor, o que muda custo e limites de páginas (P&B 24–828; cor standard 72–600) [S1]. Alternativa: converter as imagens para escala de cinza. O validador avisa
- **Imagens:** ≥ 300 DPI no tamanho impresso [S3]; em P&B, fotos convertidas para cinza com contraste ajustado para papel não revestido [prática]
- Tipografia [prática]: serifada no miolo, corpo 10–12 pt, entrelinha de 120–145%, 60–75 caracteres por linha, texto justificado com **hifenização pt-BR**; legenda em corpo menor
- Cabeçalho ou rodapé com título ou capítulo e fólio; sem fólio nas páginas em branco, nas aberturas de capítulo e nas pranchas de página inteira [prática]
- Gutter conforme o número de páginas e margem externa ≥ 0,25" (≥ 0,375" com sangria) [S1]
- **Digital:** EPUB 3 **reflowable**, em que as figuras acompanham o fluxo do texto [S13]. Em `rich`, quando a posição exata da imagem importa, considerar EPUB fixed-layout [S13]. A KDP aceita EPUB para o Kindle [prática]

## Geradores
| Origem | O que gera |
|---|---|
| `llm_text` | Sumário e plano de capítulos; escrita assistida ou rascunho por capítulo; revisão (ortografia, coesão, consistência de nomes e fatos); legendas e texto alternativo das imagens; sinopse, orelha e quarta capa |
| `upload` | Manuscrito do autor (DOCX, Markdown, ODT) dividido em capítulos; **fotos e figuras do autor**, com crédito e licença |
| `ai_image` | Capa; e, conforme o nível, vinhetas, aberturas de capítulo, ilustrações de cena com elenco consistente (mesma receita do colorir: âncora + sheets) e ilustrações de página inteira |
| `procedural` | Composição tipográfica (paginação, hifenização, viúvas e órfãs, sumário paginado, índice remissivo); **posicionamento de figuras** (perto da primeira menção, no topo ou na base da página, sem quebrar parágrafo); numeração de figuras e tabelas; listas de figuras; gráficos e diagramas gerados a partir de dados |

## Validadores
- Sem **viúvas nem órfãs**, e sem linha de palavra única no fim do parágrafo [prática]
- Sumário e listas de figuras e de tabelas batem com a página real
- Capítulo abre em recto quando a regra está ligada
- Pré-textuais obrigatórios presentes: folha de rosto e página de créditos com ISBN, quando houver
- Consistência: nomes de personagens e termos grafados de um só jeito no livro todo
- Ortografia pt-BR (Acordo Ortográfico) e aspas e travessões tipográficos (— no diálogo)
- **Imagens:**
  - resolução ≥ 300 DPI no tamanho impresso [S3]
  - imagem dentro da margem de segurança, salvo prancha com sangria
  - toda figura numerada é citada no texto ("ver Figura 3") e aparece perto da citação (mesma página ou seguinte)
  - toda figura tem legenda e texto alternativo para o EPUB
  - toda imagem de terceiros tem crédito e licença registrados
  - imagem colorida num livro P&B gera um aviso, porque muda a tinta e o custo do livro todo [S4]
- Consistência de personagem e estilo entre ilustrações, quando `spot` ou `rich` (mesmos validadores do colorir)
- Contagem de páginas dentro dos limites do canal e do tipo de tinta [S1]
- **Declaração de IA:** texto e imagens *gerados* devem ser declarados; o que é só *assistido* (revisão, brainstorm) não precisa [S5]. A proveniência por trecho e por imagem faz essa distinção ([ADR-0023](../arquitetura/adr/0023-revisoes-e-proveniencia.md))

## Canais de saída
KDP brochura e capa dura, IngramSpark, gráfica BR (PDF/X), Kindle e outras lojas (EPUB reflowable, que é um Canal de Saída novo, `epub_reflow`; `epub_fxl` para `rich`), PDF digital.

## Relação com a v1
Não existe na v1. Reaproveita `production` (perfil de impressão, capa wrap, PDF/X), o pipeline de capa e, nas ilustrações, o mesmo `identity` + `generation` do colorir. Traz duas capacidades novas para o núcleo, que também servem a revista e apostila:
1. **Motor de composição de texto longo com figuras flutuantes**: fluxo de texto entre páginas, hifenização, viúvas e órfãs, posicionamento de figuras perto da citação. Candidatos a avaliar: Typst, WeasyPrint (HTML/CSS paginado) ou LaTeX.
2. **Canal `epub_reflow`.**

Em `none`, ele é um Tipo **barato de entregar** depois que esse motor existir. Os níveis com ilustração reaproveitam o pipeline de imagem que já estará pronto desde a fase 2.

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
