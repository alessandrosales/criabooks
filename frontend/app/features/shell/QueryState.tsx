import type { ReactNode } from "react"
import { useTranslation } from "react-i18next"

import { Button } from "~/components/ui/button"
import { Spinner } from "~/components/ui/spinner"

type Props = { isPending: boolean; error: Error | null; onRetry?: () => void; children: ReactNode }

/** Loading and error states shared by every screen that waits on a query. */
export function QueryState({ isPending, error, onRetry, children }: Props) {
  const { t } = useTranslation()
  if (isPending) {
    return (
      <div className="flex items-center gap-2 text-muted-foreground text-sm" role="status">
        <Spinner /> {t("common.loading")}
      </div>
    )
  }
  if (error) {
    return (
      <div role="alert" className="flex flex-col items-start gap-3 text-sm">
        <p>
          <strong>{t("common.error")}:</strong> {error.message}
        </p>
        {onRetry && (
          <Button variant="outline" size="sm" onClick={onRetry}>
            {t("common.retry")}
          </Button>
        )}
      </div>
    )
  }
  return <>{children}</>
}
