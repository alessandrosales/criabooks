import { Add01Icon, BookOpen02Icon, Delete02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useRef } from "react"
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
import { Arrow } from "~/components/ui/arrow"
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
import { PHOTOS } from "~/features/hub/Hub"
import { useHubEntrance } from "~/features/hub/motion"
import { useKindMap } from "~/features/kinds/queries"
import { QueryState } from "~/features/shell/QueryState"
import { revisionUrl } from "~/lib/api/client"
import type { PublicationSummary } from "~/lib/api/types"
import { cn } from "~/lib/utils"
import { useDeletePublication, usePublications } from "./queries"

const dateFormat = new Intl.DateTimeFormat("pt-BR", { day: "numeric", month: "short" })

export function LibraryPage() {
  const { t } = useTranslation()
  const publications = usePublications()
  const ref = useRef<HTMLDivElement>(null)
  useHubEntrance(ref, publications.isSuccess ? "ready" : "loading")

  return (
    <div ref={ref} className="flex flex-col gap-8">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="flex flex-col gap-2">
          <h1 className="font-heading text-3xl leading-[1.1] font-semibold tracking-[-0.025em] text-ink sm:text-4xl">
            <span className="block overflow-hidden pb-[0.04em]">
              <span data-hub-line className="block">
                {t("library.title")}
              </span>
            </span>
          </h1>
          <p data-hub-lede className="max-w-2xl text-base leading-relaxed text-ink-soft">
            {t("library.subtitle")}
          </p>
        </div>
        {publications.data && (
          <Badge variant="outline" className="w-fit shrink-0 tabular">
            {t("library.count", { count: publications.data.length })}
          </Badge>
        )}
      </header>

      <section className="flex flex-col gap-6">
        <QueryState
          isPending={publications.isPending}
          error={publications.error}
          onRetry={() => void publications.refetch()}
        >
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4">
            <li data-hub-card>
              <Card tone="mint" className="h-full min-h-64 justify-between">
                <CardHeader className="gap-3">
                  <div className="grid size-10 place-items-center rounded-xl bg-deep/10 text-deep">
                    <HugeiconsIcon icon={BookOpen02Icon} size={20} strokeWidth={1.8} aria-hidden />
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <CardTitle>{t("library.startTitle")}</CardTitle>
                    <CardDescription>{t("library.startBody")}</CardDescription>
                  </div>
                </CardHeader>
                <CardFooter>
                  <Link to="/new" className={buttonVariants()}>
                    <HugeiconsIcon icon={Add01Icon} size={16} strokeWidth={2} aria-hidden />
                    {t("library.new")}
                  </Link>
                </CardFooter>
              </Card>
            </li>
            {publications.data?.map((pub) => (
              <li key={pub.id} data-hub-card>
                <BookCard publication={pub} />
              </li>
            ))}
          </ul>
        </QueryState>
      </section>
    </div>
  )
}

function BookCard({ publication }: { publication: PublicationSummary }) {
  const { t } = useTranslation()
  const kinds = useKindMap()
  const remove = useDeletePublication()
  return (
    <Card
      tone="surface"
      notch
      size="sm"
      className="group/card h-full gap-4 bg-white transition-shadow duration-300 hover:shadow-sm"
    >
      <Link
        to={`/p/${publication.id}`}
        className="-mt-(--card-spacing) block aspect-[16/10] overflow-hidden bg-mint-soft"
        aria-label={publication.title}
      >
        {publication.thumbnail_revision_id ? (
          <img
            src={revisionUrl(publication.thumbnail_revision_id)}
            alt=""
            loading="lazy"
            className="h-full w-full object-cover transition-transform duration-500 group-hover/card:scale-[1.03]"
          />
        ) : (
          <img
            src={PHOTOS.paper}
            alt=""
            loading="lazy"
            className="h-full w-full object-cover transition-transform duration-500 group-hover/card:scale-[1.03]"
          />
        )}
      </Link>
      <CardHeader>
        <CardTitle className="line-clamp-2 text-base">
          <Link to={`/p/${publication.id}`} className="hover:underline">
            {publication.title}
          </Link>
        </CardTitle>
        <CardDescription className="text-xs">
          {kinds[publication.kind]?.label ?? publication.kind} ·{" "}
          {t("common.pages", { count: publication.page_count })}
        </CardDescription>
        <CardAction>
          <Badge variant="outline">{t(`status.${publication.status}`)}</Badge>
        </CardAction>
      </CardHeader>
      <CardFooter className="mt-auto flex items-center justify-between gap-2">
        <span className="tabular text-muted-foreground text-xs">
          {t("common.updatedShort", { date: dateFormat.format(new Date(publication.updated_at)) })}
        </span>
        <div className="flex items-center gap-1">
          <Link to={`/p/${publication.id}`} className={cn(buttonVariants({ size: "xs" }))}>
            {t("library.open")}
            <Arrow />
          </Link>
          <AlertDialog>
            <AlertDialogTrigger render={<Button variant="ghost" size="xs" />}>
              <HugeiconsIcon icon={Delete02Icon} size={14} strokeWidth={1.9} aria-hidden />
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
        </div>
      </CardFooter>
    </Card>
  )
}
