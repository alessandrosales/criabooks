import { Navigate, useOutletContext } from "react-router"

import type { PublicationContext } from "~/features/publication/PublicationLayout"

/** `/p/:id` resumes at the stage the author was last on. */
export default function PublicationIndex() {
  const { publication } = useOutletContext<PublicationContext>()
  return <Navigate to={publication.current_stage} replace />
}
