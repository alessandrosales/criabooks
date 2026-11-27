# Formatos editoriais para uma editora virtual assistida por IA

Pesquisa feita em 27/11/2026. As fontes estão numeradas como [Sn] e a lista completa fica na seção 4.
**[prática]** marca convenção de mercado ou recomendação sem fonte primária localizada. Antes de produzir em escala, confirme esses pontos com a gráfica ou o canal.

Siglas: **IA-img** = modelo de imagem; **LLM** = texto; **PROC** = algoritmo determinístico ou procedural; **LAYOUT** = motor de diagramação (paginação, grade, imposição, exportação).

---

## 0. Especificações comuns de impressão (valem para quase todos os tipos)

| Item | Valor | Fonte |
|---|---|---|
| Sangria (KDP) | 0,125" (3,2 mm) no topo, na base e na borda externa. Página com sangria = largura + 0,125" e altura + 0,25". Ex.: 6×9 vira 6,125×9,25 | [S1] |
| Sangria (gráficas BR / Japão) | 3 mm em todos os lados | [S10][S11] |
| Margem de segurança (BR / Japão) | 5 mm do corte. No Japão, 10 mm do lado da lombada | [S10][S11] |
| Margem interna KDP (gutter) | 24–150 p: 0,375"; 151–300: 0,5"; 301–500: 0,625"; 501–700: 0,75"; 701–828: 0,875" | [S1] |
| Margem externa, topo e base KDP | ≥0,25" sem sangria; ≥0,375" com sangria | [S1] |
| Resolução | ≥300 DPI no tamanho de impressão. Máximo recomendado de 600 DPI e arquivo abaixo de 650 MB | [S3] |
| Cor de capa e arquivos | CMYK recomendado pela KDP. No Japão, aceitam RGB/CMYK para cor e escala de cinza ou 1-bit ("monochrome 2 gradation") para P&B | [S3][S11] |
| Cobertura de tinta (capa) | Acima de 240% TAC causa descolamento da laminação em capas escuras (IngramSpark) | [S9] |
| Trims KDP brochura | 5×8, 5,06×7,81, 5,25×8, 5,5×8,5, 6×9, 6,14×9,21, 6,69×9,61, 7×10, 7,44×9,69, 7,5×9,25, 8×10, 8,25×6, 8,25×8,25, 8,5×8,5, 8,5×11, 8,27×11,69 (A4) | [S1] |
| Trims KDP capa dura | 5,5×8,5, 6×9, 6,14×9,21, 7×10, 8,25×11 | [S1] |
| Páginas KDP (brochura) | P&B: 24–828. Cor standard: 72–600. Cor premium: 24–828. 8,5×11 e 8,5×8,5: máx. 590. Capa dura: 75–550 | [S1] |
| Papel KDP | Cor standard: 50–61 lb (74–90 g/m²). Cor premium: 60–71 lb (88–105 g/m²). Groundwood não serve para alta cobertura de tinta | [S4] |
| Formatos japoneses (corte, mm) | B5 182×257 · A5 148×210 · B6 128×182 · Shinsho 114×182 · Bunko 105×148 | [S11] |
| Divulgação de IA (KDP) | É obrigatório declarar texto, imagens (capa e miolo) e traduções **gerados** por IA. Conteúdo só **assistido** (edição, brainstorm) não precisa ser declarado | [S5] |
| Low-content (KDP) | Não exige ISBN e não pode usar o ISBN grátis. Sem Expanded Distribution e sem séries. É obrigatório marcar a caixa "Low-content". **Livros de puzzle e de colorir NÃO contam como low-content** | [S2] |

---

## 1. Fichas por tipo

### 1.1 Livro de colorir (infantil, adulto, mandala)
| Aspecto | Conteúdo |
|---|---|
| Definição | Ilustrações em traço (line art) para o leitor colorir |
| Estrutura | Página de rosto, "este livro pertence a", página de teste de cor, N ilustrações, créditos. Cada ilustração fica no anverso com o verso em branco, para a tinta não vazar [prática] |
| Produção | Miolo P&B. Trims mais comuns 8,5×11 e 8,5×8,5 [prática]. Traço vetorial ou bitmap 1-bit/cinza a 300+ DPI [S3]. Papel KDP fino: peça prova antes [S4]. Infantil: traço grosso e áreas grandes. Adulto: detalhe fino. Mandala: simetria radial [prática] |
| Público e subnichos | Infantil por idade (2–4, 4–8), adulto antiestresse, mandala, temáticos (animais, cidades), cor por número, educativo |
| IA-img / LLM / PROC | **IA-img**: line art (exige pós-processamento para binarizar e fechar contornos). **PROC**: mandalas e padrões por simetria radial ou tesselação, vetorização e fechamento de regiões. **LLM**: títulos, temas, legendas e textos de capa |
| Qualidade | Contornos fechados (dá para testar com flood fill), nenhum cinza ou preenchimento sólido indesejado, espessura de traço compatível com a idade, nada importante na margem de segurança, verso em branco |
| Canais | KDP brochura (sem low-content [S2]), PDF imprimível para venda direta (Etsy, Hotmart), gráfica BR |

### 1.2 Livro ilustrado infantil (picture book)
| Aspecto | Conteúdo |
|---|---|
| Definição | Narrativa curta em que texto e imagem dividem a história, pensada página a página |
| Estrutura | O padrão é **32 páginas**. A contagem segue múltiplos de 8 porque a impressão é feita em cadernos de 8 ou 16 páginas; 40 também é comum. Guardas não entram na contagem [S14][S15]. Em offset, 32 é o tamanho mais econômico [S15]. Depois do front matter sobram cerca de 12–14 spreads para a história [S15][prática] |
| Produção | Colorido com sangria total. Trims quadrados (8,5×8,5, 8,25×8,25) ou paisagem (8,25×6) [S1]. Na KDP, cor premium a partir de 24 páginas [S1]. 300 DPI [S3]. No digital: EPUB 3 fixed-layout com spreads sintéticos [S13] ou Kindle Kids' Book Creator |
| Público | 0–3 (board book), 3–8, livros personalizados (nome da criança), educativos (valores, emoções) |
| IA-img / LLM / PROC | **LLM**: texto rimado ou prosa, divisão em page turns, descrição de cada cena. **IA-img**: ilustrações, com **consistência de personagem** como principal desafio. **LAYOUT**: posição do texto em área livre, spreads, sangria |
| Qualidade | Mesmo personagem em todas as cenas, texto legível sobre a arte, nada crítico na dobra do spread, vocabulário adequado à idade, gancho no virar de página |
| Canais | KDP brochura e capa dura, IngramSpark, Kindle fixed-layout, Apple Books (EPUB FXL), PDF |

### 1.3 Mangá
| Aspecto | Conteúdo |
|---|---|
| Definição | Quadrinho japonês, tradicionalmente P&B com retícula, lido da **direita para a esquerda** |
| Estrutura | Série > volume (tankōbon) > capítulo > página > painel > balão. Tamanhos de tankōbon mais comuns: B6 (128×182 mm) e A5 (148×210 mm) [S12]. Há também o "pequeno B6" de 112×174 mm e o shinsho [S11][S12]. Volumes costumam ter cerca de 180–250 páginas [prática] |
| Produção | Sangria de 3 mm, segurança de 5 mm e 10 mm na lombada [S11]. Miolo em cinza ou 1-bit [S11]. Arte-final costuma ser feita a 600 DPI para traço e retícula [prática]. No digital, EPUB FXL com `page-progression-direction="rtl"` na spine e `primary-writing-mode="horizontal-rl"` (exigido pela Kindle para Virtual Panels em mangá) [S6][S13] |
| Público | Shōnen, shōjo, seinen, josei, kodomo |
| IA-img / LLM / PROC | **LLM**: roteiro (name), decupagem em painéis, diálogos, SFX. **IA-img**: painéis em estilo mangá, retícula. **PROC**: gerar a grade de painéis, posicionar balões na ordem de leitura RTL, aplicar retícula. **LAYOUT**: espelhar a paginação (a página 1 fica à direita) |
| Qualidade | Leitura RTL coerente nos painéis e nos balões, personagens consistentes, contraste em 1-bit sem moiré, texto fora da sangria |
| Canais | KDP (Kindle Create com opção RTL [S6]), PDF, plataformas de mangá digital. Impressão em gráfica com encadernação à direita [prática] |

### 1.4 Manhwa / Webtoon (scroll vertical)
| Aspecto | Conteúdo |
|---|---|
| Definição | Quadrinho digital em tira vertical contínua, quase sempre colorido, pensado para celular |
| Estrutura | Série > temporada > episódio > tira vertical > painel. O ritmo vem do espaço vertical entre painéis [prática] |
| Produção | **WEBTOON**: cada imagem com menos de 800 px de largura e 1280 px de altura (o sistema fatia o que passar disso). JPG ou PNG, até 2 MB por imagem, até 100 imagens e 20 MB por episódio. Thumbnail de episódio 160×151 (handbook), que pode ter mudado [S7]. **Tapas**: 940 px de largura, sem limite de altura, PNG/JPG/GIF, até 10 MB; thumbnail 300×300 [S8]. Cor RGB [prática] |
| Público | Romance, fantasia, BL/GL, ação, slice-of-life. Público mobile jovem |
| IA-img / LLM / PROC | **LLM**: roteiro episódico com cliffhanger e diálogo. **IA-img**: painéis coloridos. **PROC/LAYOUT**: montar a tira com gutters verticais, fatiar em blocos de até 800×1280, comprimir abaixo de 2 MB |
| Qualidade | Leitura em celular (fonte grande), nenhum balão cortado no ponto de fatiamento, limites de tamanho e peso respeitados, consistência de personagem |
| Canais | WEBTOON Canvas, Tapas, Tappytoon/Lezhin (curadoria), Instagram em carrossel [prática] |

### 1.5 HQ / graphic novel ocidental
| Aspecto | Conteúdo |
|---|---|
| Definição | Quadrinho em páginas lido da esquerda para a direita. Pode ser edição periódica (comic book) ou álbum/GN |
| Estrutura | Edição de cerca de 22–32 páginas ou GN com mais de 64; página > painel > balão/legenda [prática] |
| Produção | Comic book EUA em torno de 6,625×10,25" [prática]. Na KDP, 6,625×10,25 não é padrão: os mais próximos são 7×10 e 6,69×9,61 [S1]. Colorido com sangria e 300 DPI [S1][S3]. Digital: Kindle Create Comics com Guided View/painéis [S6] e EPUB FXL |
| Público | Super-herói, indie, infantojuvenil (estilo Dog Man), não ficção em quadrinhos |
| IA-img / LLM / PROC | Mesmo pipeline do mangá, com direção LTR e cor. **PROC** para a grade de painéis e balões |
| Qualidade | Fluxo Z de leitura, letreiramento legível, cores dentro do gamut CMYK |
| Canais | KDP, IngramSpark, Kindle/comiXology, PDF |

### 1.6 Revista / magazine
| Aspecto | Conteúdo |
|---|---|
| Definição | Publicação periódica com seções fixas e matérias variáveis |
| Estrutura | **Front of book** (capa, sumário, carta do editor, cartas), **feature well** (matérias principais) e **back of book** (colunas, roteiros, resenhas, puzzles) [S22]. Grade de 3 colunas como padrão, 4 em FOB/BOB e 2 em features [S22]. Folio com nome e data em cada página [S22]. Expediente (masthead/impressum) na frente ou no fim [S22]. Miolo em múltiplos de 4 (lombada canoa) [prática] |
| Produção | A4, 8,5×11 ou ~20,2×26,6 cm [prática]. Couché colorido, 300 DPI, sangria de 3 mm [S10] |
| Público | Nichos temáticos, revistas corporativas, zines |
| IA-img / LLM / PROC | **LLM**: pauta, matérias, títulos, olhos, legendas. **IA-img**: ilustrações e capas (com divulgação [S5]). **LAYOUT**: grade modular, templates de seção, fluxo de texto entre colunas e páginas (é o mais exigente em layout) |
| Qualidade | Seções iguais entre edições (template), sem viúvas e órfãs, hierarquia tipográfica, checagem de fatos |
| Canais | PDF digital, Issuu-like, gráfica (canoa), KDP 8,5×11 |

### 1.7 Material de estudo / apostila / workbook
| Aspecto | Conteúdo |
|---|---|
| Definição | Conteúdo didático com teoria, exemplos e exercícios para fazer no próprio livro |
| Estrutura | Unidade > lição > teoria > exemplo resolvido > exercícios > revisão; **gabarito** no fim ou destacável; espaço para resposta [prática] |
| Produção | 8,5×11 ou A4 em P&B, com margem interna conforme a contagem de páginas [S1]. Para PDF imprimível em casa, margens de 0,5" ou mais [prática] |
| Público | Alfabetização, matemática por série, concursos, idiomas, ENEM |
| IA-img / LLM / PROC | **LLM**: teoria, enunciados, distratores, explicações. **PROC**: exercícios parametrizados (contas, frações, caligrafia pontilhada) e o gabarito calculado. **IA-img**: ilustrações de apoio (opcional) |
| Qualidade | Gabarito validado por máquina (PROC) ou revisado, alinhamento à BNCC ou ao currículo-alvo, progressão de dificuldade, espaço de resposta suficiente |
| Canais | KDP (não é low-content), PDF imprimível, Hotmart, escolas |

### 1.8 Livro de atividades (recortar, colar, ligar pontos, labirintos)
| Aspecto | Conteúdo |
|---|---|
| Definição | Coletânea mista de atividades lúdicas, em geral infantil |
| Estrutura | Seções por tipo de atividade ou por tema; instruções curtas por página; gabarito (labirintos, diferenças) [prática] |
| Produção | 8,5×11 P&B ou colorido [S1]. Páginas de recorte só de um lado, com linha tracejada [prática] |
| Público | 3–5 (pré-escrita), 6–9, temáticos (férias, dinossauros) |
| IA-img / LLM / PROC | **PROC**: labirintos (spanning tree aleatória: recursive backtracker dá corredores longos, Kruskal dá muitos becos curtos [S18]), ligar pontos (amostrar o contorno de um vetor e numerar), jogo dos 7 erros (diff controlado), caça-palavras. **IA-img**: ilustração base. **LLM**: instruções e temas |
| Qualidade | Labirinto "perfeito" (um único caminho, sem regiões isoladas) [S18], pontos numerados sem sobreposição, nível adequado à idade, gabarito correto |
| Canais | KDP (puzzle e atividade não são low-content [S2]), PDF imprimível |

### 1.9 Recortes / papercraft / paper dolls
| Aspecto | Conteúdo |
|---|---|
| Definição | Moldes para recortar, dobrar e colar, que viram objetos 3D, bonecas com roupas ou cenários |
| Estrutura | Instruções, folhas de molde (corte = linha sólida, dobra = tracejada, abas de cola), montagem passo a passo [prática] |
| Produção | O papel fino de POD (50–71 lb [S4]) não serve bem para 3D. Prefira **PDF imprimível** em cartão de 180 g/m² ou mais, ou gráfica com papel especial [prática]. Imprimir só de um lado [prática] |
| Público | Hobby adulto (modelos), infantil (paper dolls), educação (sólidos geométricos) |
| IA-img / LLM / PROC | **PROC**: planificação de malha 3D (unfolding), abas, marcas de dobra; é a parte crítica. **IA-img**: texturas e estampas das faces e roupas. **LLM**: instruções |
| Qualidade | Planificação fecha sem sobreposição, abas nas arestas certas, peças cabem na folha (A4/Letter) com margem de impressora caseira |
| Canais | PDF imprimível (principal), gráfica, KDP como suplemento [prática] |

### 1.10 Palavras cruzadas, caça-palavras, sudoku, criptogramas
| Aspecto | Conteúdo |
|---|---|
| Definição | Livros de passatempos com instâncias geradas, uma ou mais por página, e soluções |
| Estrutura | Instruções > puzzles numerados (por dificuldade ou tema) > soluções no fim [prática] |
| Produção | P&B, 8,5×11 ou 6×9; letra grande (large print) para o público 60+ [prática] |
| Público | Adultos e idosos (large print), infantil, temáticos (bíblico, esportes), idiomas |
| **Cruzadas** | Padrão NYT: 15×15 (21×21 aos domingos), lado ímpar, simetria rotacional de 180°, mínimo de 3 letras, **nenhuma casa sem cruzamento**, máximo de 78 palavras com tema e 72 sem tema, até 140 no domingo [S16]. Cruzadas diretas brasileiras costumam usar outra convenção (dica dentro da grade) [prática] |
| **Sudoku** | Solução **única** é o padrão para livros e jornais. O mínimo comprovado é 17 pistas [S17]. Não existe padrão aceito para classificar dificuldade; use técnicas humanas exigidas [S17] |
| **Criptograma** | Substituição monoalfabética que mantém os espaços entre palavras (Aristocrat). Nenhuma letra cifra para si mesma [S19] |
| **Caça-palavras** | Grade N×N com 8 direções opcionais, preenchimento aleatório e sem formar palavrões por acaso [prática] |
| IA-img / LLM / PROC | **PROC**: grades, preenchimento por busca com backtracking em dicionário, solvers para checar unicidade, cifras. **LLM**: listas temáticas de palavras e **dicas de cruzadas** (precisam de validação). **IA-img**: só ilustrações decorativas e capa |
| Qualidade | O solver confirma solução única (sudoku), todas as palavras do dicionário são válidas, dica bate com a resposta, nenhuma letra mapeia para si mesma, solução impressa idêntica à instância |
| Canais | KDP brochura (não é low-content [S2]), PDF, jornais e apps |

### 1.11 Livros-jogo (escolha sua aventura, desafios, escape book)
| Aspecto | Conteúdo |
|---|---|
| Definição | Narrativa não linear em que o leitor escolhe o caminho; pode ter regras, dados e puzzles |
| Estrutura | **Gamebook clássico** (Fighting Fantasy): cerca de 400 seções numeradas, atributos (Habilidade, Energia, Sorte), dados, inventário, regras no início [S20]. **CYOA**: grafo de nós com vários finais [prática]. **Escape book**: história mais puzzles; cada resposta leva ao próximo trecho, com verificação por QR/site ou checker no fim, dicas e soluções. Alguns exigem recortar e dobrar o livro (EXIT/Kosmos) [S21] |
| Produção | 5,5×8,5 ou 6×9 P&B (gamebook) [prática]. Escape: colorido, às vezes com encartes [S21] |
| Público | Nostálgicos de RPG, juvenil, famílias (escape), educação |
| IA-img / LLM / PROC | **PROC**: grafo de seções (alcançabilidade, sem nós órfãos, ciclos controlados), **embaralhar a numeração** das seções, balanceamento de combate (simulação Monte Carlo), checar respostas. **LLM**: texto de cada seção e enigmas. **IA-img**: ilustrações de cena e pistas visuais |
| Qualidade | Todo nó é alcançável e todo caminho termina, referências "vá para X" corretas, ao menos uma rota vencível, puzzle com solução única e justa |
| Canais | KDP, PDF, EPUB reflowable com links internos [prática] |

### 1.12 Tutorial / how-to em livro ("aprenda a desenhar")
| Aspecto | Conteúdo |
|---|---|
| Definição | Instrução visual em passos incrementais |
| Estrutura | Introdução e materiais > projetos > passos (imagem N = imagem N−1 + novo traço destacado) > página de prática [prática] |
| Produção | 8,5×11 ou 8×10 P&B ou cor [S1], 300 DPI [S3] |
| Público | Infantil (desenhar bichos), adulto (lettering, crochê, origami) |
| IA-img / LLM / PROC | **IA-img**: desenho final. **PROC**: decompor o desenho final em passos progressivos (ordem de traços sobre o vetor), destaque do traço novo. **LLM**: texto de cada passo |
| Qualidade | Cada passo acrescenta só o que é novo (diff monotônico), o último passo é idêntico ao final, instruções testáveis |
| Canais | KDP, PDF, Kindle fixed-layout |

### 1.13 Planners / journals (low-content)
| Aspecto | Conteúdo |
|---|---|
| Definição | Páginas repetitivas para o usuário preencher (agenda, diário, log, prompts) [S2] |
| Estrutura | Capa, identificação, calendário anual, mensal, semanal/diário, trackers, notas [prática] |
| Produção | 6×9, 8,5×11, A5-like (KDP 5,5×8,5) [S1]. P&B. Mínimo de 24 páginas [S1] |
| Público | Produtividade, gratidão, fitness, finanças, estudantes, professores |
| IA-img / LLM / PROC | **PROC/LAYOUT**: templates repetidos, calendários datados (feriados, início da semana), linhas e grids. **LLM**: prompts de journaling e frases. **IA-img**: capa e ornamentos |
| Qualidade | Datas corretas para o ano e a localidade, variação suficiente para não ser "conteúdo duplicado" [prática], marcar como low-content [S2] |
| Canais | KDP low-content (sem ISBN, sem distribuição expandida, sem série [S2]), PDF imprimível e digital (hyperlinked para tablet) [prática] |

### 1.14 Livro convencional (com ou sem imagens) — *adicionado depois da pesquisa original*
| Aspecto | Conteúdo |
|---|---|
| Definição | Ficção ou não ficção organizada em capítulos, em que o texto conduz. Pode ter de zero imagens (romance) a imagem em quase todo spread (receitas, viagem): figuras com legenda, pranchas, aberturas de capítulo, caderno de fotos |
| Estrutura | Pré-textuais (falsa folha de rosto, folha de rosto, créditos/ficha catalográfica, dedicatória, sumário) > capítulos > pós-textuais (notas, referências, índice, sobre o autor) [prática] |
| Produção | Trims KDP 5×8, 5,25×8, 5,5×8,5, 6×9 [S1]; BR 14×21 e 16×23 cm [prática]. P&B sem sangria, gutter por nº de páginas [S1]. Serifada 10–12 pt, justificado com hifenização [prática]. Digital: EPUB 3 reflowable [S13] |
| IA-img / LLM / PROC | **LLM**: plano de capítulos, escrita assistida, revisão, legendas, sinopse. **PROC**: composição tipográfica e posicionamento de figuras. **IA-img**: capa e, conforme o nível, vinhetas e ilustrações. **Upload**: fotos e figuras do autor. Sangria e tinta colorida valem para o livro inteiro na KDP [S1][S4] |
| Qualidade | Sem viúvas e órfãs, sumário com páginas corretas, capítulo em recto, consistência de nomes, declaração de IA gerado vs assistido [S5] |
| Canais | KDP, IngramSpark, gráfica BR, Kindle/EPUB reflowable, PDF |

---

## 2. Taxonomia comum proposta

| Conceito | Definição | Atributos-chave | Exemplos |
|---|---|---|---|
| **Publicação** | Produto editorial com identidade, metadados e versões | título, autor, idioma, ISBN?, low-content?, divulgação de IA [S5], série/edição | "Mandalas Vol. 2", Revista #14 |
| **Série / Edição** | Agrupa publicações (volumes, números, temporadas) | periodicidade, numeração, template herdado | Tankōbon vol. 3, temporada de webtoon |
| **Formato / Tipo** | Esquema que define regras estruturais e validadores | direção de leitura (LTR/RTL/vertical), unidade de conteúdo, pipelines, validadores | coloring, picture_book, manga, webtoon, puzzle_book |
| **Seção** | Divisão lógica e hierárquica | tipo (front matter, capítulo, episódio, unidade, seção do gamebook, gabarito), ordem | Capítulo 3, "Back of book", Soluções |
| **Página** | Superfície física/paginada (ou fatia na tira vertical) | lado (recto/verso), máster/template, folio, sangria? | p. 17, fatia 800×1280 |
| **Spread** | Par de páginas tratado como uma composição | esquerda/direita conforme a direção, arte cruzando a dobra | spread de picture book |
| **Bloco / Elemento** | Unidade posicionável dentro da página | tipo (texto, imagem, painel, balão, puzzle-grid, linha de escrita, molde), bbox, z-order, vínculo | painel, balão, grade de sudoku, aba de cola |
| **Ativo (Asset)** | Recurso gerado ou importado, versionado | origem (IA-img, LLM, PROC, upload), seed/prompt, resolução, licença, hash | PNG de painel, instância de sudoku + solução |
| **Estilo** | Regras visuais e de voz reutilizáveis | paleta, traço, tipografia, grade, tom do texto, style ref/LoRA | "mangá shōnen P&B", "aquarela infantil" |
| **Personagem / Elenco** | Entidade com aparência e voz consistentes | ref sheet, descrição canônica, expressões, voz | protagonista do picture book |
| **Perfil de Impressão** | Especificação física de um alvo | trim, sangria, margens por nº de páginas, cor/papel, DPI, TAC, limites de páginas | KDP 8,5×11 P&B, Gráfica BR A5 |
| **Canal de Saída** | Destino com regras de empacotamento e metadados | formato (PDF/X, EPUB FXL, KPF, JPG fatiado), limites, metadados obrigatórios | KDP paperback, WEBTOON Canvas, PDF imprimível |
| **Validador** | Regra verificável por tipo ou canal | severidade, automático/humano | solução única, contorno fechado, ≤2 MB por imagem |
| *(extra)* **Gerador procedural** | Algoritmo determinístico com seed | parâmetros, seed, saída + solução | labirinto Kruskal, cruzada 15×15 |

Relações: Publicação 1–N Seção 1–N Página/Spread 1–N Bloco → referencia Ativo. Publicação → Formato, Estilo, Elenco. Renderização = Publicação × Perfil de Impressão × Canal de Saída (um mesmo conteúdo sai em vários canais).

---

## 3. Pipelines compartilhados

● principal · ○ secundário/opcional · — não se aplica

| Tipo | IA-img | LLM | PROC | LAYOUT | Observação |
|---|---|---|---|---|---|
| Colorir (infantil/adulto) | ● | ○ | ○ (binarizar, fechar contornos) | ○ | 1 ilustração por página |
| Colorir mandala | ○ | ○ | ● (simetria radial) | ○ | |
| Picture book | ● | ● | — | ● (spreads, texto sobre arte) | consistência de personagem |
| Mangá | ● | ● | ● (grade de painéis, balões RTL, retícula) | ● | compartilha o "motor de quadrinhos" |
| Webtoon | ● | ● | ● (montar e fatiar a tira) | ● | mesmo motor, saída vertical |
| HQ ocidental | ● | ● | ● (painéis/balões LTR) | ● | mesmo motor, LTR e cor |
| Revista | ○ | ● | — | ●● (grade e fluxo de texto) | layout mais complexo |
| Apostila/workbook | ○ | ● | ● (exercícios + gabarito) | ● | |
| Atividades | ● | ○ | ● (labirinto, ligar pontos, 7 erros) | ● | |
| Papercraft | ○ (texturas) | ○ | ●● (planificação 3D) | ● | |
| Puzzles (cruzadas, sudoku, caça-palavras, cripto) | ○ (decoração) | ○ (palavras/dicas) | ●● (geração + solver) | ● (grade + soluções) | |
| Livro-jogo / escape | ○ | ● | ● (grafo, embaralhar, checar) | ● | |
| Tutorial how-to | ● | ● | ● (decomposição em passos) | ● | |
| Planner/journal | ○ (capa) | ○ (prompts) | ● (calendários, templates) | ● | low-content |

**Agrupamentos de pipeline:**
1. **Ilustração por página** (IA-img + pós-PROC): colorir, atividades, tutorial.
2. **Narrativa ilustrada** (LLM → cenas → IA-img com elenco consistente): picture book, livro-jogo ilustrado.
3. **Motor de quadrinhos** (LLM roteiro → painéis → IA-img → PROC balões/grade → exportação por direção): mangá, webtoon, HQ.
4. **Gerador + solver** (PROC com seed → validação → página de puzzle + solução): puzzles, labirintos, sudoku, exercícios de workbook, grafo de gamebook.
5. **Template repetido** (PROC/LAYOUT): planners, journals, seções fixas de revista.
6. **Diagramação editorial** (LLM texto longo + grade): revista, apostila.

Todos terminam no mesmo estágio: **LAYOUT → Perfil de Impressão → Canal de Saída**, com os validadores comuns de sangria, margem, DPI, contagem de páginas e divulgação de IA.

---

## 4. Fontes

- [S1] KDP – Trim size, bleed and margins: https://kdp.amazon.com/en_US/help/topic/GVBQ3CMEQW3W2VL6
- [S2] KDP – Low-content books: https://kdp.amazon.com/en_US/help/topic/GGE5T76TWKA85DJM
- [S3] KDP – Images/300 DPI: https://kdp.amazon.com/en_US/help/topic/G202169030
- [S4] KDP – Paper and ink options: https://kdp.amazon.com/en_US/help/topic/G201834180
- [S5] KDP – Content guidelines (AI-generated vs AI-assisted): https://kdp.amazon.com/en_US/help/topic/G200672390
- [S6] KDP – Kindle Create Comics (RTL, Guided View): https://kdp.amazon.com/en_US/help/topic/GJMRD9F78MS9F43R ; KDP fixed-layout/manga metadata: https://kdp.amazon.com/help/topic/G9GSTY4LTRT39D4Z ; KDP comics: https://kdp.amazon.com/en_US/how-to-publish-comics-graphic-novels
- [S7] WEBTOON – Creators Resource Handbook: https://webtoons-static.pstatic.net/creator101/en/pdf/Creators-Resource-Handbook-Updated.pdf ; thumbnails: https://webtooncanvas.zendesk.com/hc/en-us/articles/32913712749588
- [S8] Tapas – Creating a comic episode: https://www.creators.tapas.io/creating-a-comic-episode
- [S9] IngramSpark – Manufacturing and File Setup Tips: https://help.ingramspark.com/hc/en-us/articles/5338636202637-Manufacturing-and-File-Setup-Tips ; File problems: https://help.ingramspark.com/hc/en-us/articles/6443532453901
- [S10] Printi – Guia de impressão: https://www.printi.com.br/assets/final/pdf/Guia-de-impressao.pdf ; Unicamp DGA – Procedimento para impressão: https://www.dga.unicamp.br/Conteudos/Documentos/Procedimento_para_Impressao.pdf
- [S11] Ryokuyou (gráfica de doujinshi) – Manual básico: https://www.ryokuyou.co.jp/doujin/manual/basic_en.html
- [S12] Wikipedia – Tankōbon: https://en.wikipedia.org/wiki/Tank%C5%8Dbon ; booklog (tamanhos JP): https://booklog.jp/hon/column/book-size-20170519
- [S13] W3C EPUB 3.3: https://www.w3.org/TR/epub-33/ ; IDPF EPUB FXL: https://idpf.org/epub/fxl/ ; Apple Books layout metadata: https://help.apple.com/itc/booksassetguide/en.lproj/itc2cf4d26eb.html ; DAISY FXL: https://kb.daisy.org/publishing/docs/fxl/overview.html
- [S14] Lerner Books – Picture book page counts demystified: https://lernerbooks.blog/2018/01/picture-book-page-counts-demystified.html
- [S15] Writers' Rumpus – Why 32 pages: https://writersrumpus.com/2013/09/24/why-thirty-two-pages
- [S16] Wikipedia – The New York Times Crossword: https://en.wikipedia.org/wiki/The_New_York_Times_crossword
- [S17] McGuire et al. – There is no 16-clue Sudoku: https://arxiv.org/abs/1201.0749 ; Mathematics of Sudoku: https://en.wikipedia.org/wiki/Mathematics_of_Sudoku ; SudokuWiki – Creation and Grading: https://www.sudokuwiki.org/Sudoku_Creation_and_Grading.pdf
- [S18] Wikipedia – Maze generation algorithm: https://en.wikipedia.org/wiki/Maze_generation_algorithm
- [S19] American Cryptogram Association – samples: https://www.cryptogram.org/resources/samples/ ; NPL – Cryptograms guide: https://enigma.puzzlers.org/guide/crypts
- [S20] Wikipedia – Fighting Fantasy: https://en.wikipedia.org/wiki/Fighting_Fantasy
- [S21] Kosmos – EXIT The Book: https://www.kosmos.de/en/products/exit%C2%AE-das-buch-tagebuch-der-zeit ; Room Escape Artist – Enigma escape book: https://roomescapeartist.com/2023/01/04/enigma-interactive-escape-book-game-book-review/
- [S22] Nancy Kay Clark – Magazine Design (apresentação): https://www.slideshare.net/slideshow/nancy-kay-clarks-centennial-presentation/14673146 ; Eye Magazine – Anatomy of a magazine: https://eyemagazine.com/feature/article/anatomy-of-a-magazine

### Lacunas (confirmar antes de produzir)
- Fichas técnicas oficiais de Clube de Autores e UICLAP (trims, sangria): não encontrei. Na busca só apareceu PDF/X-1a citado por terceiros.
- Spec oficial do NYT (o PDF de submissão) não foi lido; os números vêm da Wikipedia.
- Thumbnail atual do WEBTOON pode ter mudado; confirme no help center.
- DPI para mangá 1-bit (600 DPI) e trim do comic book EUA (6,625×10,25) são [prática].
