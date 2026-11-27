# ADR-0022: Regras do caça-palavras

- **Status:** Aceita
- **Data:** 2026-11-27

## Contexto
O caça-palavras é o primeiro Tipo procedural e define o padrão dos outros.

## Decisão
Grade e dificuldade configuráveis; direções por nível (fácil: → ↓; médio: + diagonais; difícil: + invertidas); normalização de acentos opcional; listas temáticas por LLM validadas contra dicionário; **gabarito** automático no fim; **seed reproduzível**.

## Consequências
- Lista de bloqueio de palavrões por idioma para o preenchimento aleatório.
- Teste de propriedade: toda palavra aparece exatamente uma vez.
