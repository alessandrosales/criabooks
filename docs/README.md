# Documentação: Book Studio v2

Este é o ponto de partida. A documentação está em pt-BR, e o código, os identificadores e os commits estão em inglês ([ADR-0009](arquitetura/adr/0009-idiomas.md)).

## Produto
- [Visão](produto/visao.md): o que é a editora virtual, para quem e quais princípios seguimos
- [Glossário](produto/glossario.md): a linguagem do domínio. Os nomes de classes e tabelas saem daqui
- [Roadmap](produto/roadmap.md): fases da v2 e ordem de chegada dos Tipos

## Formatos editoriais
- [Visão geral dos formatos](formatos/README.md): taxonomia, grupos de pipeline e especificações comuns de impressão
- Uma ficha por Tipo em `formatos/<tipo>.md`
- [Pesquisa completa com fontes](pesquisa/formatos-editoriais.md)

## Arquitetura
- [Visão geral](arquitetura/visao-geral.md): monorepo, processos e fluxo de uma geração
- [Contextos do backend](arquitetura/contextos.md): responsabilidades, dependências e camadas
- [Contrato de plugin de Tipo](arquitetura/plugins.md)
- [Frontend](arquitetura/frontend.md)
- [ADRs](arquitetura/adr/README.md): uma por decisão tomada

## v1
- [Análise da v1](v1/analise.md): o que existe, o que portamos, o que descartamos e como importar os livros
