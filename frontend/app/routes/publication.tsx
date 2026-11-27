import { PublicationLayout } from "~/features/publication/PublicationLayout"
import { libraryCrumb, PublicationTitle, type RouteHandle } from "~/features/shell/crumbs"

export const handle: RouteHandle = {
  crumbs: (match) => {
    const id = match.params.id ?? ""
    return [libraryCrumb, { label: <PublicationTitle id={id} />, to: `/p/${id}` }]
  },
}

export default PublicationLayout
