# Formatos editoriais: visão geral

Cada formato vira um **Tipo** (plugin) no backend ([contrato](../arquitetura/plugins.md)). As fichas abaixo trazem estrutura, especificações de produção, geradores, validadores e canais. A base é a [pesquisa com fontes](../pesquisa/formatos-editoriais.md) de 27/11/2026.

## Catálogo

| Formato | Tipo | Grupo de pipeline | Status |
|---|---|---|---|
| [Livro de colorir](colorir.md) | `coloring_book` | 1. Ilustração por página | v2.0 (fase 2, paridade v1) |
| [Caça-palavras](caca-palavras.md) | `word_search` | 4. Gerador + solver | v2.0 (fase 3) |
| [Palavras cruzadas](palavras-cruzadas.md) | `crossword` | 4. Gerador + solver | v2.0 (fase 3): cruzadas diretas; grade numerada depois |
| [Sudoku, criptograma e outros puzzles lógicos](puzzles-logicos.md) | `sudoku, cryptogram` | 4. Gerador + solver | Roadmap (fase 4) |
| [Livro de atividades](atividades.md) | `activity_book` | 1 + 4 (ilustração + gerador/solver), seções mistas | Roadmap (fase 4) |
| [Mangá](manga.md) | `manga` | 3. Motor de quadrinhos | Roadmap (fase 5) |
| [Manhwa / Webtoon](webtoon.md) | `webtoon` | 3. Motor de quadrinhos (saída vertical) | Roadmap (fase 5) |
| [HQ / graphic novel ocidental](hq.md) | `comic` | 3. Motor de quadrinhos | Roadmap (fase 5) |
| [Livro ilustrado infantil (picture book)](picture-book.md) | `picture_book` | 2. Narrativa ilustrada | Roadmap |
| [Livro convencional (com ou sem imagens)](livro.md) | `prose_book` | 6. Diagramação editorial (+ 1/2 quando ilustrado) | Roadmap |
| [Revista / magazine](revista.md) | `magazine` | 6. Diagramação editorial + 5. Template repetido | Roadmap |
| [Material de estudo / apostila / workbook](apostila.md) | `workbook` | 6. Diagramação editorial + 4. Gerador + solver | Roadmap |
| [Recortes / papercraft / paper dolls](papercraft.md) | `papercraft` | 4. Gerador (planificação) + 1. Ilustração | Roadmap |
| [Livro-jogo (escolha sua aventura, desafios, escape book)](livro-jogo.md) | `gamebook` | 2. Narrativa ilustrada + 4. Gerador (grafo) | Roadmap |
| [Tutorial / how-to ("aprenda a desenhar")](tutorial.md) | `tutorial` | 1. Ilustração por página + procedural (passos) | Roadmap |
| [Planner / journal (low-content)](planner.md) | `planner` | 5. Template repetido | Roadmap |

## Taxonomia comum

```
Workspace
└── Publicação ── Tipo principal, Perfil de Impressão, Estilo, Elenco, metadados (ISBN, low-content, declaração de IA)
    ├── (Série / Edição)                       roadmap
    └── Seção ── Tipo da seção, papel: front_matter | body | answer_key | back_matter
        └── Página / Spread ── lado, número, template
            └── Bloco ── image | text | panel | balloon | puzzle_grid | answer_grid | cut_template …
                └── referencia → Ativo → Revisão (imutável, com Proveniência)

Saída = Publicação × Perfil de Impressão × Canal de Saída
```

Detalhes de cada termo no [glossário](../produto/glossario.md).

## Grupos de pipeline

Os 16 formatos cabem em 6 pipelines. Todos terminam no mesmo estágio: **Layout → Perfil de Impressão → Canal de Saída**, com validadores comuns de sangria, margem, DPI, contagem de páginas e declaração de IA.

| # | Grupo | Fluxo | Formatos |
|---|---|---|---|
| 1 | **Ilustração por página** | IA-img → pós-processamento procedural → página | colorir, atividades, tutorial |
| 2 | **Narrativa ilustrada** | LLM (bíblia, roteiro) → cenas → IA-img com elenco | picture book, livro-jogo ilustrado |
| 3 | **Motor de quadrinhos** | LLM (roteiro, painéis) → IA-img → balões/grade procedurais → direção de leitura | mangá (rtl), webtoon (vertical), HQ (ltr) |
| 4 | **Gerador + solver** | procedural com seed → solver valida → página + gabarito | caça-palavras, cruzadas, sudoku, labirinto, exercícios, grafo de gamebook |
| 5 | **Template repetido** | templates procedurais | planner, journal, seções fixas de revista |
| 6 | **Diagramação editorial** | LLM texto longo → grade e fluxo de colunas | livro convencional, revista, apostila |

| Formato | IA-img | LLM | Procedural | Layout |
|---|---|---|---|---|
| Colorir | ● | ○ | ○ (mandala ●) | ○ |
| Picture book | ● | ● | — | ● |
| Mangá, webtoon, HQ | ● | ● | ● | ● |
| Livro convencional | ○ a ● (conforme `illustration_level`) | ● | ● (composição, figuras) | ●● |
| Revista | ○ | ● | — | ●● |
| Apostila | ○ | ● | ● | ● |
| Atividades | ● | ○ | ● | ● |
| Papercraft | ○ | ○ | ●● | ● |
| Puzzles | ○ | ○ | ●● | ● |
| Livro-jogo | ○ | ● | ● | ● |
| Tutorial | ● | ● | ● | ● |
| Planner | ○ | ○ | ● | ● |

● principal · ○ secundário · — não se aplica

**Consequência para a arquitetura:** os grupos 1–3 compartilham `identity` (estilo, elenco) e `generation` (IA-img). O grupo 4 precisa de uma porta `ProceduralGenerator` + `Solver` de primeira classe. O grupo 6 precisa de um **motor de composição de texto longo** (hifenização, viúvas e órfãs, sumário paginado, figuras flutuantes perto da citação) e do canal `epub_reflow`. Todos usam `production`.

## Especificações comuns de impressão

Estes valores viram dados do contexto `production` (`PrintProfile`), não constantes no código.

| Item | Valor | Fonte |
|---|---|---|
| Sangria KDP | 0,125" (3,2 mm) no topo, na base e na borda externa | [S1] |
| Sangria gráficas BR / Japão | 3 mm | [S10][S11] |
| Margem de segurança BR | 5 mm | [S10] |
| Gutter KDP | 24–150 p: 0,375" · 151–300: 0,5" · 301–500: 0,625" · 501–700: 0,75" · 701–828: 0,875" | [S1] |
| Margem externa KDP | ≥ 0,25" sem sangria · ≥ 0,375" com sangria | [S1] |
| Resolução | ≥ 300 DPI; máx. recomendado 600 | [S3] |
| Páginas KDP brochura | P&B 24–828 · cor standard 72–600 · cor premium 24–828 | [S1] |
| Cobertura de tinta (capa) | TAC > 240% descola a laminação | [S9] |
| Declaração de IA | Obrigatório declarar conteúdo **gerado**; conteúdo **assistido** não precisa | [S5] |
| Low-content | Só planners e journals. **Colorir e puzzle não contam** | [S2] |

## Lacunas (confirmar antes de produzir)
- Fichas técnicas oficiais de Clube de Autores e UICLAP: não encontradas.
- Os números do NYT vêm da Wikipedia, não do PDF oficial de submissão.
- Dimensão atual do thumbnail do WEBTOON.
- 600 DPI para mangá 1-bit e o trim 6,625×10,25" do comic book EUA são [prática].
