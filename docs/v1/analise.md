# Análise da v1 (`../color-book-studio`)

Feita em 27/11/2026, sobre 30 commits e cerca de 15,8 mil linhas (Python + JS/HTML).

## O que a v1 faz bem
- **Pipeline de line art**: binarização, limpeza, enquadramento na resolução final (`processing/line_art.py`).
- **QA de traço** com padrão KDP: mede espessura e áreas pequenas demais para colorir e aplica engrossamento sem acumular (`processing/line_qa.py`, `web/line_check.py`).
- **Identidade por livro**: âncora de estilo, elenco fixo, design e character sheet em 4 vistas (`identity.py`, `web/book_pipeline.py`).
- **Padrões editoriais** por público e categoria: carga de leitura, tamanho de fonte, plano de beats (`standards.py`, `web/reading.py`).
- **Perfil de impressão** (KDP, gráfica), capa wrap, PDF/X-3 via Ghostscript (`print_profile.py`, `layout/*`).
- **Briefing e bíblia** estruturados (`brief.py`) e roteiro por LLM (`story.py`).
- **Provider codex** (ChatGPT Plus por device code) com fallback de modelo e tamanho (`auth/codex.py`, `providers/codex.py`).
- **Backup/restore** em zip com validação sem estado parcial (`web/archive.py`).
- Já existe uma [discovery editorial](../../../color-book-studio/docs/discovery/padroes-editoriais-e-contexto.md) com fontes.

## O que motiva a v2
| Problema | Onde | Efeito |
|---|---|---|
| Arquivo de API monolítico | `web/app.py`: 1.796 linhas, 46 rotas, além de `routers/studio.py` (37) e `brief.py` (14) | Toda mudança toca o mesmo arquivo; regras de negócio misturadas com HTTP |
| Persistência em JSON solto | `web/store.py` (875 linhas), `output/web/<id>/session.json` | Sem transação, sem migração, sem consulta |
| Frontend vanilla monolítico | `static/app.js` (2.443 linhas), `index.html` (932) | Sem componentes, sem tipos, difícil evoluir |
| Gerações em threads dentro do processo HTTP | `web/app.py` | Reiniciar o servidor perde trabalho |
| Prompts como strings no código | `prompts.py`, `story.py` | Sem versionamento nem teste do prompt |
| Domínio preso a "livro de colorir" | todo o código | Não acomoda outros formatos |
| Regenerar sobrescreve | `store.py` | Sem histórico nem proveniência |

## Destino de cada módulo

| v1 | Destino v2 | Ação | Fase |
|---|---|---|---|
| `processing/line_art.py` | `production` | **Portar** com testes | 2 |
| `processing/line_qa.py`, `web/line_check.py` | `production` (validador de traço) + plugin `coloring_book` (limites por categoria) | **Portar** | 2 |
| `processing/caption.py`, `typography.py` | `production` (legendas/balões) + `identity` (fonte detectada) | **Portar** | 2 |
| `print_profile.py` | `production.domain.PrintProfile` | **Portar** como dados | 2 |
| `layout/pdf.py`, `layout/cover.py`, `layout/pdfx.py` | `production` (Canais `print_pdf`, `cover_wrap`, `pdfx`) | **Portar** | 2 |
| `identity.py`, `web/book_pipeline.py` | `identity` | **Portar** e generalizar além de colorir | 2 |
| `brief.py` | `kinds/plugins/coloring_book` (briefing) + `identity` (bíblia) | **Dividir** | 2 |
| `standards.py`, `web/reading.py` | plugin `coloring_book` (dados) + validador genérico de leitura | **Portar** | 2 |
| `presets.py` + `static/page-layouts/*`, `font-presets/*` | plugin `coloring_book` (categorias cozy, kids, kawaii, adult); manga/manhwa reservados aos Tipos da fase 5 | **Portar** os dados | 2 / 5 |
| `prompts.py`, `story.py` | Templates Jinja2 do plugin + `generation` (porta de texto) | **Reescrever** como templates | 2 |
| `page_layout.py` | `production` (layout de página a partir de instrução) | **Portar** | 2 |
| `providers/{codex,openai,gemini}.py`, `providers/base.py` | `generation/infrastructure` atrás de `ImageGenerator`/`TextGenerator` | **Portar** | 2 |
| `providers/{replicate,local}.py` | — | **Descartar** por ora ([ADR-0008](../arquitetura/adr/0008-provedores-e-portas.md)) | — |
| `auth/codex.py`, `web/auth_flow.py` | `generation/infrastructure/codex_auth` | **Portar**; só no modo local ([ADR-0016](../arquitetura/adr/0016-codex-somente-local.md)) | 2 |
| `web/archive.py` | `production` (export/import de workspace) | **Reescrever** sobre o banco + blobs | 2+ |
| `config.py`, `config/book.yaml` | `config.py` (settings de processo) + `settings_schema` do plugin | **Dividir** | 1–2 |
| `fsutil.py` | `assets/infrastructure/LocalBlobStorage` | **Absorver** | 1 |
| `models.py` | domínios de `publishing`/`identity` | **Absorver** | 1–2 |
| `web/app.py`, `web/store.py`, `web/routers/*` | — | **Descartar**; substituídos pelos routers por contexto | — |
| `web/static/*` (JS/HTML/CSS) | — | **Descartar**; substituídos pelo frontend React | — |
| `tests/*` (17 arquivos) | `backend/tests/` | **Portar** junto com cada módulo | 2 |

## Importador v1 → v2 (fase 2)
Origem: `output/web/<id>/` (7 livros, cerca de 341 MB no momento da análise) + `output/web/{settings.json, characters/, style/}`.

| v1 | v2 |
|---|---|
| `<id>/session.json` | `Publication(kind="coloring_book")` + `Section(body)` + `Page`/`Block` |
| `pages/*.png` (final), `raw/*.png` (original) | `Asset` com duas revisões (`raw` → `processed`), proveniência marcada `imported_from_v1` |
| `cover/`, `extras/` | Bloco da capa; seções `front_matter`/`back_matter` |
| `style/anchor.png`, `style/reference.png` | `identity.StyleAnchor`, fonte de referência |
| `characters/` | `identity.Character` + `CharacterSheet` |
| `settings.json` | `workspace.Settings` |

Regras: é idempotente por id da v1 (reimportar não duplica), valida tudo antes de gravar (como o `archive.py` da v1) e nunca escreve na pasta da v1.
