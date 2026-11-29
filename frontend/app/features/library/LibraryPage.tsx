import { Add01Icon, Delete02Icon, Download01Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useMemo, useRef, useState } from "react"
import { useTranslation } from "react-i18next"
import { Link } from "react-router"
import { toast } from "sonner"

import { BrandMark } from "~/components/brand-mark"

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
import { archiveUrl, useDeletePublication, usePublications } from "./queries"

const dateFormat = new Intl.DateTimeFormat("pt-BR", { day: "numeric", month: "short" })

type CategoryFilter = "all" | "coloring" | "puzzles" | "comics" | "prose"

const CATEGORY_KINDS: Record<Exclude<CategoryFilter, "all">, ReadonlySet<string>> = {
  coloring: new Set(["coloring_book"]),
  puzzles: new Set([
    "word_search",
    "crossword",
    "maze",
    "dot_to_dot",
    "sudoku",
    "cryptogram",
    "activity_book",
  ]),
  comics: new Set(["manga", "webtoon", "comic"]),
  prose: new Set(["prose_book"]),
}

const CATEGORY_ORDER: CategoryFilter[] = ["all", "coloring", "puzzles", "comics", "prose"]

function matchesCategory(kind: string, filter: CategoryFilter): boolean {
  if (filter === "all") return true
  return CATEGORY_KINDS[filter].has(kind)
}

function effectiveStatus(pub: PublicationSummary): PublicationSummary["status"] {
  if (pub.status === "archived") return "archived"
  if (pub.current_stage === "export") return "ready"
  if (pub.status === "draft" && pub.current_stage !== "briefing") return "in_progress"
  return pub.status
}

export function LibraryPage() {
  const { t } = useTranslation()
  const publications = usePublications()
  const [category, setCategory] = useState<CategoryFilter>("all")
  const ref = useRef<HTMLDivElement>(null)
  useHubEntrance(ref, publications.isSuccess ? "ready" : "loading")

  const allPubs = publications.data ?? []
  const filtered = useMemo(
    () => allPubs.filter((pub) => matchesCategory(pub.kind, category)),
    [allPubs, category],
  )

  return (
    <div ref={ref} className="flex flex-col gap-6">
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
            {t("library.count", { count: filtered.length })}
          </Badge>
        )}
      </header>

      <nav aria-label={t("library.filters.aria")} className="flex flex-wrap items-center gap-2">
        {CATEGORY_ORDER.map((cat) => {
          const count = allPubs.filter((pub) => matchesCategory(pub.kind, cat)).length
          const active = category === cat
          return (
            <button
              key={cat}
              type="button"
              onClick={() => setCategory(cat)}
              className={cn(
                "inline-flex cursor-pointer items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-medium transition-colors",
                active
                  ? "border-deep bg-deep text-on-deep"
                  : "border-border bg-surface text-ink-soft hover:text-ink",
              )}
            >
              <span>{t(`library.filters.${cat}`)}</span>
              <span className={cn("tabular", active ? "opacity-80" : "opacity-60")}>{count}</span>
            </button>
          )
        })}
      </nav>

      <section className="flex flex-col gap-6">
        <QueryState
          isPending={publications.isPending}
          error={publications.error}
          onRetry={() => void publications.refetch()}
        >
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4">
            {category === "all" && (
              <li data-hub-card>
                <Card tone="mint" className="h-full min-h-64 justify-between">
                  <CardHeader className="gap-3">
                    <div className="grid size-10 place-items-center rounded-xl bg-deep/10 p-2">
                      <BrandMark variant="symbol" decorative className="h-full w-full" />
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
            )}
            {filtered.map((pub) => (
              <li key={pub.id} data-hub-card>
                <BookCard publication={pub} />
              </li>
            ))}
          </ul>
          {category !== "all" && filtered.length === 0 && (
            <p className="text-muted-foreground text-sm">{t("library.filters.empty")}</p>
          )}
        </QueryState>
      </section>
    </div>
  )
}

function BookCard({ publication }: { publication: PublicationSummary }) {
  const { t } = useTranslation()
  const kinds = useKindMap()
  const remove = useDeletePublication()
  const status = effectiveStatus(publication)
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
          <Badge
            variant={status === "in_progress" ? "secondary" : "outline"}
            className={cn(status === "ready" && "border-mint-deep bg-mint text-deep")}
          >
            {t(`status.${status}`)}
          </Badge>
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
          <a
            href={archiveUrl(publication.id)}
            download
            title={t("library.exportHint")}
            className={buttonVariants({ variant: "ghost", size: "xs" })}
          >
            <HugeiconsIcon icon={Download01Icon} size={14} strokeWidth={1.9} aria-hidden />
            {t("library.export")}
          </a>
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
