# Mangá

| | |
|---|---|
| **Tipo (código)** | `manga` |
| **Status** | Roadmap (fase 5) |
| **Grupo de pipeline** | 3. Motor de quadrinhos ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | **rtl** |
| **Etapas** | todas |

## Definição
Quadrinho japonês, tradicionalmente P&B com retícula, lido da direita para a esquerda. Demografias: shōnen, shōjo, seinen, josei, kodomo.

## Estrutura
- Série > volume (tankōbon) > capítulo > página > painel > balão
- Volumes costumam ter 180–250 páginas [prática]

## Produção
- Tankōbon: B6 (128×182 mm) e A5 (148×210 mm) [S12]
- Sangria 3 mm, segurança 5 mm, 10 mm do lado da lombada [S11]
- Miolo cinza ou 1-bit; arte-final a 600 DPI [prática]
- Digital: EPUB FXL com `page-progression-direction="rtl"` e `primary-writing-mode="horizontal-rl"` [S6][S13]

## Geradores
| Origem | O que gera |
|---|---|
| `llm_text` | Roteiro (name), decupagem em painéis, diálogos, SFX |
| `ai_image` | Painéis em estilo mangá com elenco consistente |
| `procedural` | Grade de painéis, balões na ordem RTL, retícula; paginação espelhada |

## Validadores
- Leitura RTL coerente em painéis e balões
- Consistência de personagem
- 1-bit sem moiré
- Texto fora da sangria

## Canais de saída
KDP (Kindle Create com RTL [S6]), PDF, gráfica com encadernação à direita [prática]

## Relação com a v1
A v1 tem a categoria `manga` em `presets.py`, a fonte `font-presets/manga.png` e 5 layouts de painel em `static/page-layouts/manga/`.

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
