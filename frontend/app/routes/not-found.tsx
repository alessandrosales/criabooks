import { Link } from "react-router"

import { BrandMark } from "~/components/brand-mark"

export default function NotFound() {
  return (
    <main className="flex flex-col items-start gap-4 py-8">
      <BrandMark variant="symbol" className="h-10 w-auto" />
      <h1 className="font-heading text-2xl font-semibold text-ink">404</h1>
      <p className="text-muted-foreground text-sm">Página não encontrada.</p>
      <Link to="/" className="text-sm font-medium text-deep underline">
        Voltar para a biblioteca
      </Link>
    </main>
  )
}
