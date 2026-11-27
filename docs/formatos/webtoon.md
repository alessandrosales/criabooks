# Manhwa / Webtoon

| | |
|---|---|
| **Tipo (código)** | `webtoon` |
| **Status** | Roadmap (fase 5) |
| **Grupo de pipeline** | 3. Motor de quadrinhos (saída vertical) ([visão geral](README.md#grupos-de-pipeline)) |
| **Direção de leitura** | **vertical** |
| **Etapas** | todas |

## Definição
Quadrinho digital em tira vertical contínua, quase sempre colorido, pensado para celular.

## Estrutura
- Série > temporada > episódio > tira vertical > painel; o ritmo vem do espaço vertical [prática]

## Produção
- **WEBTOON:** imagens < 800 px de largura e < 1280 px de altura, JPG/PNG ≤ 2 MB, ≤ 100 imagens e ≤ 20 MB por episódio [S7]
- **Tapas:** 940 px de largura, sem limite de altura, ≤ 10 MB [S8]
- RGB [prática]

## Geradores
| Origem | O que gera |
|---|---|
| `llm_text` | Roteiro episódico com cliffhanger |
| `ai_image` | Painéis coloridos |
| `procedural` | Montagem da tira com gutters, fatiamento e compressão (Canal de Saída `webtoon_strip`) |

## Validadores
- Nenhum balão cortado no ponto de fatiamento
- Limites de dimensão e peso do canal
- Fonte legível no celular

## Canais de saída
WEBTOON Canvas, Tapas, Instagram em carrossel [prática]

## Relação com a v1
A v1 tem a categoria `manhwa` e 5 layouts em `static/page-layouts/manhwa/`; hoje saem como páginas impressas.

---
As referências [Sn] estão na [pesquisa](../pesquisa/formatos-editoriais.md#4-fontes). **[prática]** marca convenção sem fonte primária, que precisa ser validada com a gráfica ou o canal.
