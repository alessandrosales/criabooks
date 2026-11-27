# Visão do produto

## Em uma frase
O **Book Studio** é uma editora virtual: a pessoa descreve o que quer publicar (um livro de colorir, um livro de caça-palavras, um mangá, uma apostila) e o sistema conduz o processo editorial até o arquivo pronto para a gráfica ou para o canal digital. O processo passa por briefing, identidade visual, roteiro, páginas, capa, revisão e exportação.

## Por que uma v2
A v1 (`color-book-studio`) mostrou que o núcleo funciona: line art limpo, consistência de personagem, QA de traço, perfil de impressão KDP e PDF/X. Mas ela nasceu com um único tipo de publicação, e a interface e o backend cresceram como dois blocos únicos (`web/app.py` com cerca de 1.800 linhas e `static/app.js` com cerca de 2.400). A v2 separa responsabilidades para que **cada novo tipo de publicação seja um plugin**, sem precisar de outro sistema ([análise da v1](../v1/analise.md)).

## Para quem
| Persona | O que quer | Primeiro Tipo |
|---|---|---|
| **Autor independente / publisher KDP** (a pessoa usuária hoje) | Produzir vários títulos por mês com qualidade de gráfica | Colorir, puzzles |
| **Educador / criador de material didático** | Apostilas e atividades alinhadas à série escolar, com gabarito | Apostila, atividades (roadmap) |
| **Quadrinista / roteirista** | Prototipar e produzir mangá, manhwa e HQ com elenco consistente | Quadrinhos (roadmap) |
| **Pequena editora / estúdio** (futuro SaaS) | Várias pessoas num mesmo workspace, séries e edições | Todos |

## O que o produto é
- **Multi-formato** desde o modelo de dados: Publicação → Seções → Páginas → Blocos, com o Tipo como plugin ([ADR-0003](../arquitetura/adr/0003-nucleo-com-plugins-de-tipo.md)).
- **Pronto para impressão primeiro.** O PDF de miolo, a capa wrap e o PDF/X precisam passar nos validadores da KDP e das gráficas. O digital (EPUB FXL, tira de webtoon) entra pelo mesmo modelo, como outro Canal de Saída ([ADR-0005](../arquitetura/adr/0005-impressao-primeiro.md)).
- **Assistido, não automático às cegas.** Cada etapa pode ser revisada, regenerada e revertida. Nada se perde, porque toda geração é uma revisão ([ADR-0023](../arquitetura/adr/0023-revisoes-e-proveniencia.md)).
- **Verificável.** Os padrões da categoria (espessura de traço, carga de leitura, solução única de puzzle, margens) são dados e validadores, não apenas texto de prompt.

## O que o produto não é (por enquanto)
- Não é uma loja nem um distribuidor: exportamos o arquivo e a pessoa publica no canal.
- Não é um editor de diagramação livre como o InDesign. A diagramação é guiada pelo Tipo e pelo Perfil de Impressão.
- Não é multiusuário na v2.0. Ela é local e de uma pessoa, mas com `workspace_id` no modelo para virar SaaS sem reescrever ([ADR-0001](../arquitetura/adr/0001-local-pronto-para-saas.md)).

## Princípios
1. **Um núcleo, muitos Tipos.** Se dois Tipos precisam da mesma coisa (capa, elenco, PDF), ela vive no núcleo.
2. **Gerar é barato, perder é caro.** Revisões imutáveis com proveniência.
3. **Algoritmo quando dá, IA quando precisa.** Grade de cruzadas, labirinto e gabarito são procedurais e reproduzíveis por seed. IA fica para o que exige criatividade.
4. **Padrão editorial é dado.** Cada regra de categoria tem fonte (ver [pesquisa](../pesquisa/formatos-editoriais.md)) e vira um validador testável.
5. **Prompts são artefatos versionados**, não strings escondidas no código ([ADR-0024](../arquitetura/adr/0024-prompts-como-templates.md)).
6. **Transparência de IA.** A proveniência alimenta a declaração de conteúdo gerado por IA exigida pela KDP.

## Métricas de sucesso da v2.0
- Paridade com a v1 no livro de colorir: um livro de 24+ páginas que passa nos validadores KDP, sem edição manual de arquivo.
- Um livro de caça-palavras e um de cruzadas diretas com 50 puzzles e gabarito, gerados de forma reproduzível pela seed.
- Adicionar um Tipo novo sem tocar em `publishing`, `production` ou no frontend genérico, salvo telas específicas.
- Importar os livros da v1 sem perda.
