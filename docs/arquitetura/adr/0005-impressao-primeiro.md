# ADR-0005: Impressão primeiro, com Canal de Saída abstrato

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
Os canais de venda atuais são impressos (KDP, gráfica). Digital (EPUB FXL, webtoon) e jogos interativos são desejados, mas cada um traz regras próprias.

## Decisão
A v2.0 entrega `print_pdf`, `cover_wrap` e `pdfx`. **Canal de Saída** é uma abstração de `production` desde o início, para `epub_fxl`, `webtoon_strip` e `interactive` entrarem depois sem mudar o modelo. "Jogos" na v2.0 são **livros-jogo impressos**.

## Consequências
- Os validadores são por canal (limites de 2 MB/800 px do WEBTOON, por exemplo).
- Jogos interativos no navegador ficam fora do escopo.

## Alternativas consideradas
- Digital de primeira classe já: multiplica o escopo de validação.
