# Criabooks · Book Studio v2

**Editora virtual assistida por IA, local-first, para levar uma ideia do briefing ao exemplar final.**

O **Book Studio v2** reúne **19 formatos editoriais** — de livros de colorir e palavras cruzadas a mangás, webtoons, livros ilustrados e romances — sobre um único núcleo editorial. Você descreve a obra, define a identidade visual e narrativa, acompanha a produção página a página (ou no **Piloto Automático**) e exporta arquivos prontos para **Amazon KDP, gráfica ou plataformas digitais**.

> Documentação completa em [docs/README.md](docs/README.md) e guia interativo dos 19 formatos em [docs/site/index.html](docs/site/index.html).

---

## O que o produto resolve

Criar publicações completas costuma exigir dezenas de ferramentas desconectadas, perda de consistência entre páginas e retrabalho manual na hora de fechar o arquivo para impressão. O Book Studio v2 unifica esse fluxo com quatro princípios:

- **Um núcleo, muitos formatos** — capa, elenco, âncora de estilo, perfil de impressão, fila de jobs, revisões e exportação vivem no núcleo; cada formato entra como um plugin de Tipo.
- **Algoritmo quando possível, IA quando necessário** — caça-palavras, cruzadas, labirintos, sudoku, criptogramas, ligar pontos, planners e papercraft são gerados por algoritmos determinísticos (com *seed* e verificação por *solver*). A IA atua onde faz diferença: escrita, ilustração, pistas e revisão.
- **Gerar é barato; perder trabalho é caro** — toda imagem, texto, grade ou PDF vira uma revisão imutável com proveniência registrada (provedor, modelo, seed e data). Jobs longos salvam checkpoints para pausar, cancelar e retomar sem desperdiçar progresso.
- **Padrões editoriais verificáveis** — sangria, gutter, direção de leitura (`LTR`, `RTL`, `vertical`), QA de traço (*Line QA*), solução única em puzzles e checagem de *preflight* antes da exportação.

---

## Catálogo de 19 formatos (4 motores)

| Motor | Formatos suportados | Destaques | Saídas |
| :--- | :--- | :--- | :--- |
| **Colorir** (`coloring`) | Livro de colorir | Line art P&B, QA de traço, verso em branco, legendas opcionais, Piloto Automático retomável | `PDF`, `PDF/X`, `Capa Wrap` |
| **Puzzles & Papelaria** (`puzzles`) | Caça-palavras, Palavras cruzadas (diretas), Labirinto, Ligar pontos, Sudoku, Criptograma, Livro de atividades (seções mistas), Planner / Journal, Papercraft | Geração procedural por *seed*, *solver* de validação, listas e pistas via LLM, gabarito automático | `PDF + Gabarito`, `PDF/X`, `Capa Wrap` |
| **Quadrinhos & Ilustrados** (`comics`) | Mangá, Webtoon, HQ / Comic, Livro ilustrado infantil | Leitura `RTL` (mangá), retícula P&B, balões e painéis, edição por painel, elenco consistente | `PDF`, `EPUB FXL`, `Webtoon Strip`, `Capa Wrap` |
| **Prosa & Editorial** (`prose`) | Livro convencional, Apostila / Workbook, Livro-jogo / Escape, Tutorial, Revista | Sumário estruturado, abertura em página ímpar (*recto*), redação e revisão por capítulo, ilustrações opcionais | `PDF`, `EPUB Reflowable`, `Capa Wrap` |

---

## Fluxo editorial em 4 etapas

Todos os formatos compartilham a mesma experiência guiada no workspace:

1. **Briefing** — defina tema, público, volume e regras técnicas em formulários dinâmicos gerados por JSON Schema, com sugestões assistidas por IA.
2. **Guia & Identidade** — construa a Bíblia editorial, a âncora visual (*StyleAnchor* com presets e nível de detalhe), o elenco com *character sheets* e o roteiro/sumário no editor TipTap.
3. **Páginas & Capítulos** — gere em lote, por página individual ou via **Piloto Automático**; faça edição pontual por instrução, crie a capa, rode a revisão por IA e inspecione a obra na pré-visualização em livro 3D.
4. **Exportação & Preflight** — valide margens, resolução, traço e estrutura no *preflight* e empacote o exemplar final com histórico de versões.

---

## Provedores de IA

Configuráveis globalmente em `/settings` ou sobrescritos por publicação:

- **ChatGPT / Codex (local)** — autentica com sua conta ChatGPT via login local (sem custo adicional de API).
- **OpenAI API** — geração de texto e imagens via `OPENAI_API_KEY`.
- **Google Gemini API** — geração de texto e imagens via `GEMINI_API_KEY`.

---

## Como rodar localmente

### Pré-requisitos
- **Python 3.12** e [`uv`](https://docs.astral.sh/uv/)
- **Node.js 22+** e `npm`
- **Ghostscript** *(opcional)* — necessário apenas para conversão `PDF/X` e rasterização
- **Fonte japonesa** *(só para livros em japonês)*: `fonts-ipafont-gothic` (Debian/Ubuntu) ou a variável de ambiente `CBG_CJK_FONT` apontando para um `.ttf`. Os idiomas latinos usam as fontes Liberation que vêm no projeto e ficam incorporadas a todo PDF, como o KDP exige.

### Subir o ambiente

```bash
make setup   # instala dependências do backend (uv) e frontend (npm)
make dev     # sobe API (:8001) + worker + web (:5173) juntos via honcho
```

- **Interface web:** `http://localhost:5173`
- **API & Swagger UI:** `http://127.0.0.1:8001/docs`

> As migrações SQLite (Alembic) rodam automaticamente ao iniciar. Para configurar chaves de API ou ajustar a porta, copie `backend/.env.example` para `backend/.env` (suporta `BOOK_STUDIO_API_PORT`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, etc.).

### Comandos úteis

```bash
make api        # apenas a API (http://127.0.0.1:8001/docs)
make worker     # apenas o worker assíncrono de jobs
make web        # apenas o frontend Vite (http://localhost:5173)
make api-types  # regenera tipos TypeScript a partir do OpenAPI
make check      # ruff + import-linter + biome + mypy + tsc + pytest + vitest
make e2e        # testes Playwright em portas isoladas (8100 / 5174)
```

---

## Arquitetura em resumo

```text
 navegador (React Router SPA :5173) ──HTTP/JSON──▶ API (FastAPI :8001) ──SQL──▶ SQLite (var/book_studio.db)
             ▲                                         │ enfileira Job                  ▲
             │ SSE (progresso em tempo real)           ▼                                │
             └────────────────────────────────── Worker (book-studio-worker) ───────────┘
                                                       │
                                                       ▼
                                          Provedores de IA · BlobStorage (var/blobs/)
```

```text
colot-book-studio-v2/
├── backend/    Python 3.12 · FastAPI · SQLAlchemy 2 · Alembic · monólito modular (7 contextos + 4 motores)
├── frontend/   React Router 8 (SPA) · shadcn/ui · Tailwind 4 · TanStack Query · TipTap · i18n pt-BR
├── docs/       visão de produto, fichas dos 19 formatos, arquitetura, ADRs e site estático de docs
├── Makefile    setup · dev · api · worker · web · api-types · check · e2e
└── Procfile    orquestração local (honcho)
```

### Migrando obras da v1

Livros criados no `color-book-studio` (v1) podem ser importados preservando páginas, personagens e revisões:

```bash
cd backend && uv run book-studio-import-v1
```

---

## Documentação

- [Visão do produto](docs/produto/visao.md) e [Roadmap](docs/produto/roadmap.md)
- [Catálogo de formatos editoriais](docs/formatos/README.md)
- [Arquitetura e visão geral](docs/arquitetura/visao-geral.md) e [ADRs](docs/arquitetura/adr/README.md)
- [Guia completo dos 19 formatos (HTML)](docs/site/index.html)
