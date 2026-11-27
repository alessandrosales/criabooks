import { useTranslation } from "react-i18next"
import { Link } from "react-router"
import { toast } from "sonner"

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "~/components/ui/alert-dialog"
import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import {
  Card,
  CardAction,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "~/components/ui/empty"
import { useKindMap } from "~/features/kinds/queries"
import { QueryState } from "~/features/shell/QueryState"
import type { PublicationSummary } from "~/lib/api/types"
import { useDeletePublication, usePublications } from "./queries"

const dateFormat = new Intl.DateTimeFormat("pt-BR", { dateStyle: "medium", timeStyle: "short" })

export function LibraryPage() {
  const { t } = useTranslation()
  const publications = usePublications()

  return (
    <main className="flex flex-col gap-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-heading font-semibold text-2xl tracking-tight">
            {t("library.title")}
          </h1>
          <p className="text-muted-foreground text-sm">{t("library.subtitle")}</p>
        </div>
        <Link to="/new" className={buttonVariants()}>
          {t("library.new")}
        </Link>
      </div>
      <QueryState
        isPending={publications.isPending}
        error={publications.error}
        onRetry={() => void publications.refetch()}
      >
        {publications.data?.length ? (
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-5">
            {publications.data.map((pub) => (
              <li key={pub.id}>
                <PublicationCard publication={pub} />
              </li>
            ))}
          </ul>
        ) : (
          <Empty className="border">
            <EmptyHeader>
              <EmptyTitle>{t("library.empty")}</EmptyTitle>
              <EmptyDescription>{t("library.emptyHint")}</EmptyDescription>
            </EmptyHeader>
            <EmptyContent>
              <Link to="/new" className={buttonVariants()}>
                {t("library.new")}
              </Link>
            </EmptyContent>
          </Empty>
        )}
      </QueryState>
    </main>
  )
}

function PublicationCard({ publication }: { publication: PublicationSummary }) {
  const { t } = useTranslation()
  const kinds = useKindMap()
  const remove = useDeletePublication()

  return (
    <Card size="sm" className="h-full">
      <CardHeader>
        <CardTitle>
          <Link to={`/p/${publication.id}`} className="hover:underline">
            {publication.title}
          </Link>
        </CardTitle>
        <CardDescription>{kinds[publication.kind]?.label ?? publication.kind}</CardDescription>
        <CardAction>
          <Badge variant="outline">{t(`status.${publication.status}`)}</Badge>
        </CardAction>
      </CardHeader>
      <CardFooter className="mt-auto flex items-center justify-between gap-2 text-muted-foreground text-xs">
        <span>
          {t("common.pages", { count: publication.page_count })} ·{" "}
          {t("common.updated", { date: dateFormat.format(new Date(publication.updated_at)) })}
        </span>
        <AlertDialog>
          <AlertDialogTrigger render={<Button variant="ghost" size="xs" />}>
            {t("common.delete")}
          </AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>
                {t("library.deleteTitle", { title: publication.title })}
              </AlertDialogTitle>
              <AlertDialogDescription>{t("library.deleteBody")}</AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>{t("common.cancel")}</AlertDialogCancel>
              <AlertDialogAction
                variant="destructive"
                disabled={remove.isPending}
                onClick={() =>
                  remove.mutate(publication.id, {
                    onSuccess: () => toast.success(t("library.deleted")),
                    onError: (e) => toast.error(e.message),
                  })
                }
              >
                {t("common.delete")}
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </CardFooter>
    </Card>
  )
}
