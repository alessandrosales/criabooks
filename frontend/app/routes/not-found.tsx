import { Link } from "react-router"

export default function NotFound() {
  return (
    <main className="flex flex-col gap-3">
      <h1 className="font-heading font-semibold text-2xl">404</h1>
      <p className="text-muted-foreground text-sm">Página não encontrada.</p>
      <Link to="/" className="text-sm underline">
        Voltar para a biblioteca
      </Link>
    </main>
  )
}
