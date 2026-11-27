import { useTranslation } from "react-i18next"
import { Outlet, useParams } from "react-router"

import { Badge } from "~/components/ui/badge"
import { JobsPanel } from "~/features/jobs/JobsPanel"
import { useKindMap } from "~/features/kinds/queries"
import { QueryState } from "~/features/shell/QueryState"
import type { Kind, PublicationTree } from "~/lib/api/types"
import { usePublication } from "./queries"

export type PublicationContext = { publication: PublicationTree; kind: Kind | undefined }

/** Stage navigation lives in the app sidebar (AppSidebar → PublicationStages). */
export function PublicationLayout() {
  const { t } = useTranslation()
  const { id = "" } = useParams()
  const publication = usePublication(id)
  const kinds = useKindMap()
  const pub = publication.data
  const kind = pub ? kinds[pub.kind] : undefined

  return (
    <QueryState
      isPending={publication.isPending}
      error={publication.error}
      onRetry={() => void publication.refetch()}
    >
      {pub && (
        <div className="flex flex-col gap-6">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="font-heading font-semibold text-2xl tracking-tight">{pub.title}</h1>
            <Badge variant="outline">{kind?.label ?? pub.kind}</Badge>
            <Badge variant="secondary">{t(`status.${pub.status}`)}</Badge>
          </div>
          <div className="grid gap-8 xl:grid-cols-[minmax(0,1fr)_22rem]">
            <section className="min-w-0">
              <Outlet context={{ publication: pub, kind } satisfies PublicationContext} />
            </section>
            <aside>
              <JobsPanel publicationId={pub.id} />
            </aside>
          </div>
        </div>
      )}
    </QueryState>
  )
}
