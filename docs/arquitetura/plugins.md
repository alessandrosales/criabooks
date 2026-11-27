# Contrato de plugin de Tipo

Decidido em [ADR-0003](adr/0003-nucleo-com-plugins-de-tipo.md) e [ADR-0013](adr/0013-contrato-de-plugin.md). O código fica em `backend/src/book_studio/kinds/`.

## Onde fica
```
kinds/
├── domain/kind.py              # contrato: PublicationKind, KindDescriptor, Stage, ValidationIssue (GeneratorSource vem de shared/provenance)
├── application/registry.py     # KindRegistry + default_registry()
├── api/router.py               # GET /api/kinds · GET /api/kinds/{key}/schemas
└── plugins/
    ├── coloring_book/kind.py
    ├── word_search/kind.py
    └── crossword/kind.py
```

## O que um Tipo declara

| Membro | Status | Para quê |
|---|---|---|
| `descriptor` (`key`, `label`, `description`, `stages`, `sources`) | ✅ fase 0 | Catálogo na UI; quais etapas do workspace aparecem |
| `briefing_schema: type[BaseModel]` | ✅ fase 0 | JSON Schema que o frontend renderiza como formulário |
| `settings_schema: type[BaseModel]` | ✅ fase 0 | Configurações técnicas: trim, grade, seed… |
| `validate_briefing(briefing)` | ✅ fase 0 | Regras além do schema (rodam depois da validação Pydantic; `KindRegistry.validate_briefing` faz os dois) |
| `reading_direction` | fase 5 | `ltr` · `rtl` · `vertical` |
| `default_print_profile` | fase 2 | Perfil sugerido (ex.: KDP 8,5×11 P&B) |
| `plan_outline(briefing) -> Outline` | fase 2/3 | Sumário: cenas por página, lista de puzzles |
| `generators: Mapping[BlockType, Generator]` | fase 2/3 | Como cada tipo de bloco é gerado |
| `validators: Sequence[Validator]` | fase 2/3 | Padrões da categoria (traço, solução única…) |
| `renderers: Mapping[BlockType, Renderer]` | fase 2/3 | Bloco → raster/vetor na página |
| `prompt_templates_dir` | fase 2 | Templates Jinja2 versionados do Tipo ([ADR-0024](adr/0024-prompts-como-templates.md)) |
| `section_roles` | fase 4 | Seções automáticas (ex.: `answer_key`) |

## Geradores procedurais
Os Tipos do grupo "gerador + solver" implementam:
```python
class ProceduralGenerator(Protocol[Params, Instance, Solution]):
    def generate(self, params: Params, seed: int) -> tuple[Instance, Solution]: ...

class Solver(Protocol[Instance, Solution]):
    def solve(self, instance: Instance) -> list[Solution]: ...  # len == 1 ⇒ solução única
```
Regra: **mesma seed + mesmos parâmetros + mesma versão do gerador = mesma saída**. A versão do gerador fica registrada na proveniência.

## Registro
Na v2.0, `default_registry()` importa os plugins explicitamente. Entry points (`[project.entry-points."book_studio.kinds"]`) só entram se surgirem plugins fora do repositório.

## Testes de contrato
`tests/contract/test_kind_contract.py` roda contra **todos** os Tipos registrados. Um Tipo novo herda os testes de graça e só entra se passar:
- `key` em snake_case minúsculo
- etapas incluem `briefing` e `export`
- schemas de briefing e de settings geram JSON Schema de objeto
- (fase 2+) geradores procedurais determinísticos por seed; renderizadores cobrem todos os tipos de bloco declarados

## Frontend
- Rótulos dos campos vêm do `title` do `Field` (em pt-BR); `x-ui-widget` e `x-enum-labels` ajustam o widget ([frontend](frontend.md#formulário-genérico-featureskindsschema-form)).
- O título da obra **não** vai no briefing: ele é da Publicação.
- O formulário genérico renderiza `GET /api/kinds/{key}/schemas` (JSON Schema).
- Para um editor específico, registra-se um componente em `frontend/app/features/kinds/<key>/`. Exemplo: o editor de grade de cruzadas. O workspace usa o componente específico quando existe e o genérico quando não.
