# Frontend

Criado com `npx shadcn@latest init --preset b1xnHBN5Q8 --template react-router` e ajustado:
- **SPA** (`ssr: false` em `react-router.config.ts`), porque a API é o backend Python ([ADR-0015](adr/0015-frontend-spa-openapi.md))
- Prettier trocado por **Biome** ([ADR-0017](adr/0017-ferramentas-de-qualidade.md)); `Dockerfile` e `@react-router/serve` removidos (não há servidor Node)
- Preset: estilo `base-sera` (componentes sobre `@base-ui/react`), cor-base `mist`, ícones **Hugeicons**, fontes Inter e Raleway

## Estrutura
```
app/
├── root.tsx                 # QueryClientProvider, i18n, ErrorBoundary
├── routes.ts                # tabela de rotas (React Router config)
├── routes/                  # módulos de rota (finos: carregam dados e montam features)
├── features/
│   ├── library/             # biblioteca de publicações
│   ├── publication/         # workspace da publicação e suas etapas
│   └── kinds/               # formulário genérico de briefing + editores por Tipo (kinds/<key>/)
├── components/ui/           # componentes shadcn (gerados; não editar à mão)
├── lib/
│   ├── api/client.ts        # openapi-fetch tipado por schema.d.ts
│   ├── api/schema.d.ts      # GERADO: `make api-types`
│   └── query.ts             # QueryClient
└── i18n/                    # react-i18next; locales/pt-BR.json
```

## Rotas (`app/routes.ts`)
| Rota | Tela |
|---|---|
| `/` | Biblioteca |
| `/new` | Escolher Tipo, título e idioma |
| `/p/:id` | Workspace (redireciona para a etapa atual) |
| `/p/:id/:stage` | Etapas do Tipo. `briefing` funciona; as demais mostram em que fase chegam |
| `/system` | Saúde da API, Tipos registrados e job de diagnóstico |
| `/settings` | *Fase 2*: provedores, conta ChatGPT (codex) |

## Formulário genérico (`features/kinds/schema-form/`)
`json-schema.ts` converte o JSON Schema do Tipo em campos (texto, textarea, inteiro, booleano, enum, lista de texto, nulável). Anotações aceitas nos `Field` do Pydantic, via `json_schema_extra`:
- `x-ui-widget: "textarea"`: texto longo
- `x-enum-labels: {valor: rótulo}`: rótulos pt-BR dos enums

A validação é do servidor: os `issues` do 422 voltam para o campo pelo `path`. Campos de formato não suportado são omitidos; eles pedem um editor específico do Tipo.

## Testes
- `npm test` (Vitest): lógica pura (`*.test.ts` em `app/`)
- `make e2e` (Playwright): sobe API (8100), worker e **build de produção** (`vite preview`, 5174) com banco próprio em `e2e/.data`. Não interfere no `make dev`. Usa o build porque o dev server re-otimiza dependências na primeira visita e recarrega a página no meio do teste

## Convenções
- Toda chamada passa por `api` (`openapi-fetch`) dentro de hooks do TanStack Query em `features/*/queries.ts`. Nada de `fetch` solto.
- Os tipos da API **nunca** são escritos à mão. Mudou o backend, roda `make api-types`.
- Progresso de job: um hook `useJobEvents(publicationId)` assina o SSE e invalida as queries afetadas.
- Textos visíveis passam por `t()`; nada de string literal na UI.
- Customização visual fica em `features/` ou `components/`, nunca dentro de `components/ui/` (gerado pelo shadcn e fora do Biome). Exceção registrada: `spinner.tsx` tem uma correção de tipo local.

## Nota sobre `openapi-typescript`
A versão 7 declara peer `typescript@^5`, e o template usa o TypeScript 6. Por isso ele roda via `npx` no script `api:types`, em vez de entrar como dependência. O script exporta o OpenAPI com `book-studio-openapi`, sem precisar da API no ar, e gera `app/lib/api/schema.d.ts` (versionado).
