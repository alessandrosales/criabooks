# Glossário (linguagem do domínio)

Os nomes em **inglês** são os do código. Quando surgir um conceito novo, ele entra aqui primeiro.

| Termo (pt-BR) | Código | Definição | Contexto |
|---|---|---|---|
| **Workspace** | `Workspace` | Dono de tudo. Na v2.0 existe um só (`local`); no SaaS, um por conta ou equipe | `workspace` |
| **Publicação** | `Publication` | Produto editorial com título, idioma, Tipo principal, perfil de impressão e metadados (ISBN, low-content, declaração de IA) | `publishing` |
| **Série / Edição** | `Series`, `Issue` | Agrupa publicações (volumes, números de revista, temporadas de webtoon). *Roadmap* | `publishing` |
| **Tipo** | `Kind` / `PublicationKind` | Plugin que define briefing, etapas, geradores, validadores e renderizadores de um formato (ex.: `coloring_book`, `word_search`) | `kinds` |
| **Tipo principal** | `Publication.kind` | Tipo que define padrões, etapas e perfil de impressão da publicação | `publishing` |
| **Seção** | `Section` | Divisão ordenada da publicação, com Tipo próprio (que pode diferir do principal) e papel (`front_matter`, `body`, `answer_key`, `back_matter`) ([ADR-0020](../arquitetura/adr/0020-secoes-tipadas.md)) | `publishing` |
| **Página** | `Page` | Superfície paginada, com lado (recto/verso), número e template. No webtoon, é uma fatia da tira | `publishing` |
| **Spread** | `Spread` | Par de páginas tratado como uma composição. A ordem esquerda/direita depende da direção de leitura | `publishing` |
| **Bloco** | `Block` | Elemento posicionável na página: `image`, `text`, `panel`, `balloon`, `puzzle_grid`, `answer_grid`, `cut_template`… | `publishing` |
| **Ativo** | `Asset` | Recurso referenciado por blocos: imagem, texto, instância de puzzle | `assets` |
| **Revisão** | `AssetRevision` | Versão imutável de um Ativo. O bloco aponta para a revisão escolhida | `assets` |
| **Proveniência** | `Provenance` | Quem e como gerou a revisão: provider, modelo, template de prompt e versão, seed, data | `generation` |
| **Briefing** | `Briefing` | Intenção do autor, estruturada pelo schema do Tipo (público, tema, tom, limites) | `kinds` / `publishing` |
| **Bíblia** | `StoryBible` | Mundo, regras e elenco derivados do briefing; trava a consistência | `identity` |
| **Estilo** | `Style` | Regras visuais e de voz reutilizáveis (traço, paleta, tipografia, tom) | `identity` |
| **Âncora de estilo** | `StyleAnchor` | Imagem-referência gerada antes da primeira página; garante que o livro inteiro tenha um só estilo | `identity` |
| **Personagem / Elenco** | `Character`, `Cast` | Entidade com design canônico e *character sheet*, reutilizada em todas as cenas | `identity` |
| **Character sheet** | `CharacterSheet` | Turnaround em 4 vistas + expressões + acessório | `identity` |
| **Etapa** | `Stage` | Passo do workspace: `briefing → identity → outline → pages → cover → review → export` | `kinds` |
| **Roteiro / Sumário** | `Outline` | Plano da publicação: cenas por página, lista de puzzles, capítulos | `publishing` |
| **Gerador** | `Generator` | O que produz um Ativo. A origem pode ser `ai_image`, `llm_text`, `procedural` ou `upload` | `generation` / `kinds` |
| **Gerador procedural** | `ProceduralGenerator` | Algoritmo determinístico por seed que devolve **instância + solução** (grade, labirinto) | `kinds` |
| **Solver** | `Solver` | Verifica uma instância procedural (solução única, todas as palavras presentes) | `kinds` |
| **Validador** | `Validator` | Regra verificável com severidade (`error`/`warning`), automática ou humana | `kinds` / `production` |
| **Problema de validação** | `ValidationIssue` | Resultado de um validador, apontando para a página ou o bloco | `kinds` |
| **Job** | `Job` | Trabalho longo persistido (gerar página, sheet, PDF), executado pelo worker | `generation` |
| **Perfil de Impressão** | `PrintProfile` | Trim, sangria, margens por número de páginas, cor/papel, DPI e múltiplos de páginas de um alvo (KDP, gráfica BR) | `production` |
| **Trim** | `trim` | Tamanho final da página depois do corte (ex.: 8,5×11") | `production` |
| **Sangria** | `bleed` | Área além do corte. KDP: 0,125"; gráfica BR: 3 mm | `production` |
| **Gutter / margem interna** | `gutter` | Margem do lado da lombada; cresce com o número de páginas | `production` |
| **Canal de Saída** | `OutputChannel` | Destino com regras de empacotamento: `print_pdf`, `cover_wrap`, `pdfx`; no futuro, `epub_fxl`, `epub_reflow` e `webtoon_strip` | `production` |
| **Pré-textuais / pós-textuais** | `front_matter` / `back_matter` | Folha de rosto, créditos, sumário… / posfácio, notas, índice… (papéis de Seção) | `publishing` |
| **Nível de ilustração** | `illustration_level` | Quanto de imagem um livro convencional tem: `none`, `ornamental`, `spot`, `figures`, `rich` | `kinds` |
| **Figura / prancha** | `figure` / `plate` | Bloco de imagem no fluxo do texto (com legenda e numeração) / imagem de página inteira | `publishing` |
| **Viúva / órfã** | `widow` / `orphan` | Linha isolada de parágrafo no topo ou na base da página; validador tipográfico | `production` |
| **Direção de leitura** | `ReadingDirection` | `ltr`, `rtl` (mangá) ou `vertical` (webtoon) | `kinds` |
| **Gabarito** | `answer_key` | Seção gerada automaticamente com as soluções dos puzzles | `publishing` |
| **Cruzadas diretas** | `CrosswordStyle.ARROW` | Formato brasileiro com as pistas dentro das células e setas ([ADR-0021](../arquitetura/adr/0021-cruzadas-diretas-primeiro.md)) | `kinds` |
| **Template de prompt** | `PromptTemplate` | Arquivo Jinja2 versionado por Tipo, cuja versão fica registrada na proveniência | `generation` |
| **Low-content** | `low_content` | Classificação KDP de planners e journals (sem ISBN). Colorir e puzzle **não** são low-content | `publishing` |
| **Declaração de IA** | `ai_disclosure` | Informa à KDP o que foi **gerado** por IA (texto, imagens, tradução) | `publishing` |
