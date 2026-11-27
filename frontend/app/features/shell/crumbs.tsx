import type { ReactNode } from "react"
import { Trans } from "react-i18next"
import type { UIMatch } from "react-router"

import { usePublication } from "~/features/publication/queries"

export type Crumb = { label: ReactNode; to?: string }

/** Route modules export `handle = { crumbs }`; the shell renders them as a shadcn Breadcrumb. */
export type RouteHandle = { crumbs?: (match: UIMatch) => Crumb[] }

export const libraryCrumb: Crumb = { label: <Trans i18nKey="app.nav.library" />, to: "/" }

export function PublicationTitle({ id }: { id: string }) {
  const { data } = usePublication(id)
  return <>{data?.title ?? "…"}</>
}
