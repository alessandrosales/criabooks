import { Download01Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useTranslation } from "react-i18next"

import { Badge } from "~/components/ui/badge"
import { buttonVariants } from "~/components/ui/button"
import { revisionUrl } from "~/lib/api/client"

type ExportItem = { name: string; revision_id: string; byte_size: number }

/** Files exported so far, newest first, each one downloadable. */
export function ExportHistory({ exports }: { exports: ExportItem[] }) {
  const { t } = useTranslation()
  return (
    <section className="flex flex-col gap-3">
      <div className="flex items-center gap-2">
        <h2 className="font-heading font-semibold text-lg">{t("coloring.export.history")}</h2>
        <Badge variant="outline">{exports.length}</Badge>
      </div>
      {exports.length === 0 ? (
        <p className="text-muted-foreground text-sm">{t("coloring.export.none")}</p>
      ) : (
        <ul className="flex flex-col divide-y border">
          {exports.map((ex) => (
            <li key={ex.revision_id} className="flex items-center justify-between gap-3 p-3">
              <div className="flex min-w-0 flex-col">
                <span className="truncate font-medium text-sm">{ex.name}</span>
                <span className="text-muted-foreground text-xs">
                  {(ex.byte_size / 1024).toFixed(0)} KB
                </span>
              </div>
              <a
                href={revisionUrl(ex.revision_id)}
                download={ex.name}
                target="_blank"
                rel="noopener noreferrer"
                className={buttonVariants({ size: "xs" })}
              >
                <HugeiconsIcon icon={Download01Icon} size={14} strokeWidth={2} aria-hidden />
                {t("coloring.export.download")}
              </a>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
