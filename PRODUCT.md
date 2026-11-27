# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
- **Primary:** an independent author and Amazon KDP publisher (the product's owner today) who produces several titles a month and needs print-shop quality without hand-editing files. Works alone, at a desk, in long sessions that mix writing a brief, waiting on AI generation and reviewing pages.
- **Future (roadmap, not built yet):** educators making workbooks and activity books; comic writers prototyping manga, manhwa and comics; small publishing studios with several people in one workspace.

## Product Purpose
Book Studio is a virtual publishing house. The author describes what to publish (a coloring book today; puzzle books, comics, workbooks and more on the roadmap) and the product walks the editorial process to a print-ready file: briefing, visual identity, script, pages, cover, review and export. Success: a 24+ page book that passes KDP/print-shop checks without manual file work, made reproducibly and resumably.

## Positioning
One editorial core with one plugin per publication Kind, so every format shares cover, cast, style anchor, print profiles and PDF output. Every generation is an immutable revision with provenance (feeds the KDP AI disclosure). Editorial standards (line weight, reading load, margins, page multiples) are verifiable data, not prompt text.

## Operating Context
- Local, single-user web app (SPA + Python API + background worker); SaaS later.
- Long-running generation jobs run in a worker and stream progress; they can be paused, cancelled and resumed.
- Inputs: a structured briefing per Kind, uploaded reference images, AI providers (the author's ChatGPT plan, OpenAI or Gemini API keys).
- Outputs: interior PDF, wrap cover PDF, PDF/X for print shops; KDP Print Previewer and physical proofs are part of the author's ritual.

## Capabilities and Constraints
- Kinds today: coloring book (full v1 parity core); word search and crossword declared, generators pending.
- Flow is a fixed sequence of stages per Kind; the author must be able to move step by step and see what to do next at each stage.
- UI language pt-BR; code in English. Content language is per publication.
- Frontend stack is fixed: React Router (SPA) + shadcn/ui (preset b1xnHBN5Q8, base-ui) + Tailwind 4 + TanStack Query.

## Brand Commitments
- Name in the UI: **Book Studio** (codename, ADR-0007; the final brand is undecided).
- Binding direction from the owner (2026-11-27): the interface is built 100% with shadcn/ui components, and every stage is a **step-by-step hub of action cards** for decisions. Visual reference supplied by the owner (earthy editorial landing composition) governs the redesign.
- UI copy is reviewed with the humanizer skill (plain, direct pt-BR, no AI tells).

## Evidence on Hand
- Real book art produced by the product: 7 v1 books (pages, character sheets, covers) under `../color-book-studio/output/web/`, importable with `book-studio-import-v1`.
- Imagery for marketing-like surfaces: licensed stock photography (free banks such as Unsplash), chosen by the owner. No testimonials, customers, metrics or press exist; never fabricate them.

## Product Principles
1. One core, many Kinds: anything two Kinds need lives in the core.
2. Generating is cheap, losing work is expensive: revisions are immutable and jobs resumable.
3. Algorithm when possible, AI when needed.
4. Editorial standards are data and checks, shown to the author before export.
5. Always show the next step: the author should never wonder what to do now.
