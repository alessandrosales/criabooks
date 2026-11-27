import { LibraryPage } from "~/features/library/LibraryPage"
import { libraryCrumb, type RouteHandle } from "~/features/shell/crumbs"

export const handle: RouteHandle = { crumbs: () => [libraryCrumb] }

export function meta() {
  return [{ title: "Biblioteca · Book Studio" }]
}

export default LibraryPage
