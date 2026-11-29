import {
  Add01Icon,
  LibraryIcon,
  ServerStack01Icon,
  Settings01Icon,
} from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { Fragment } from "react"
import { useTranslation } from "react-i18next"
import { Link, NavLink, Outlet, useLocation, useMatches, useParams } from "react-router"

import { BrandMark } from "~/components/brand-mark"

import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "~/components/ui/breadcrumb"
import { buttonVariants } from "~/components/ui/button"
import { Progress } from "~/components/ui/progress"
import { Separator } from "~/components/ui/separator"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarRail,
  SidebarTrigger,
} from "~/components/ui/sidebar"
import { AiSidebarFooter } from "~/features/ai/AiSidebarFooter"
import { useJobs } from "~/features/jobs/queries"
import { useKindMap } from "~/features/kinds/queries"
import { ImportButton } from "~/features/library/ImportButton"
import { usePublication } from "~/features/publication/queries"
import { cn } from "~/lib/utils"
import type { Crumb, RouteHandle } from "./crumbs"

const NAV = [
  { to: "/", key: "app.nav.library", end: true, icon: LibraryIcon },
  { to: "/settings", key: "app.nav.settings", end: false, icon: Settings01Icon },
  { to: "/system", key: "app.nav.system", end: false, icon: ServerStack01Icon },
] as const

export function AppShell() {
  const { t } = useTranslation()
  const location = useLocation()
  const { id: pubId, stage: currentRoute } = useParams()

  return (
    <SidebarProvider>
      <Sidebar collapsible="icon" variant="sidebar" className="border-r border-sidebar-border">
        <SidebarHeader className="h-14 justify-center px-3 group-data-[collapsible=icon]:items-center group-data-[collapsible=icon]:px-0">
          <Link
            to="/"
            aria-label={t("app.name")}
            className="flex items-center overflow-hidden px-1 group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:px-0"
          >
            <BrandMark
              variant="horizontal"
              className="h-7 w-auto group-data-[collapsible=icon]:hidden"
            />
            <span className="hidden size-8 shrink-0 place-items-center rounded-lg bg-deep p-1.5 group-data-[collapsible=icon]:grid">
              <BrandMark variant="symbol" tone="light" decorative className="h-full w-full" />
            </span>
          </Link>
        </SidebarHeader>

        <SidebarContent>
          <SidebarGroup>
            <SidebarGroupLabel>{t("workspace.studio")}</SidebarGroupLabel>
            <SidebarGroupContent>
              <SidebarMenu>
                {NAV.map((item) => {
                  const active = item.end
                    ? location.pathname === item.to
                    : location.pathname.startsWith(item.to)
                  return (
                    <SidebarMenuItem key={item.to}>
                      <SidebarMenuButton
                        isActive={active}
                        tooltip={t(item.key)}
                        render={<NavLink to={item.to} end={item.end} />}
                      >
                        <HugeiconsIcon icon={item.icon} size={16} strokeWidth={1.9} aria-hidden />
                        <span>{t(item.key)}</span>
                      </SidebarMenuButton>
                    </SidebarMenuItem>
                  )
                })}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        </SidebarContent>

        <SidebarFooter className="gap-3 border-t border-sidebar-border p-3 group-data-[collapsible=icon]:p-2">
          {pubId && (
            <div className="group-data-[collapsible=icon]:hidden">
              <ActiveBookCard publicationId={pubId} currentRoute={currentRoute} />
            </div>
          )}
          <AiSidebarFooter />
        </SidebarFooter>

        <SidebarRail />
      </Sidebar>

      <SidebarInset className="min-h-svh bg-paper">
        <header className="sticky top-0 z-20 flex h-14 shrink-0 items-center gap-3 border-b border-border/70 bg-paper/90 px-4 backdrop-blur-md lg:px-6">
          <SidebarTrigger className="-ml-1" />
          <Separator orientation="vertical" className="h-4" />
          <div className="min-w-0 flex-1">
            <AppBreadcrumb />
          </div>
          <ImportButton />
          <Link
            to="/new"
            className={cn(buttonVariants({ variant: "default", size: "sm" }), "shrink-0")}
          >
            <HugeiconsIcon icon={Add01Icon} size={16} strokeWidth={2} aria-hidden />
            <span>{t("library.new")}</span>
          </Link>
        </header>
        <main className="flex w-full flex-1 flex-col gap-6 px-4 py-6 lg:px-6">
          <Outlet />
        </main>
      </SidebarInset>
    </SidebarProvider>
  )
}

function ActiveBookCard({
  publicationId,
  currentRoute,
}: {
  publicationId: string
  currentRoute: string | undefined
}) {
  const { t } = useTranslation()
  const publication = usePublication(publicationId)
  const jobs = useJobs(publicationId)
  const kinds = useKindMap()
  const pub = publication.data
  if (!pub) return null

  const kind = kinds[pub.kind]
  const stages = kind?.stages ?? [pub.current_stage]
  // The "kind" step sits before the Kind's stages: show the saved progress there.
  const activeStage =
    currentRoute && stages.includes(currentRoute) ? currentRoute : pub.current_stage
  const stageIdx = Math.max(0, stages.indexOf(activeStage))
  const stagePercent = Math.round(((stageIdx + 1) / Math.max(1, stages.length)) * 100)

  const runningJob = jobs.data?.find((j) => j.status === "running" || j.status === "queued")
  const percent = runningJob ? Math.round((runningJob.progress ?? 0) * 100) : stagePercent

  return (
    <Link
      to={`/p/${pub.id}/${activeStage}`}
      className="flex flex-col gap-2 rounded-lg border border-border bg-surface p-3 transition-colors hover:bg-mint-soft/50"
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-medium text-ink-muted">
          {runningJob ? t("jobs.status.running") : t("workspace.activeBook")}
        </span>
        <span className="tabular text-[11px] font-medium text-deep">{percent}%</span>
      </div>
      <p className="truncate font-heading text-sm font-semibold text-ink" title={pub.title}>
        {pub.title}
      </p>
      <Progress value={percent} className="h-1.5" />
      <p className="truncate text-xs text-ink-soft">
        {runningJob?.message || `${t(`stages.${activeStage}`)} (${stageIdx + 1}/${stages.length})`}
      </p>
    </Link>
  )
}

function AppBreadcrumb() {
  const matches = useMatches()
  const crumbs: Crumb[] = matches.flatMap(
    (match) => (match.handle as RouteHandle | undefined)?.crumbs?.(match) ?? [],
  )
  if (crumbs.length === 0) return null
  return (
    <Breadcrumb>
      <BreadcrumbList>
        {crumbs.map((crumb, index) => {
          const last = index === crumbs.length - 1
          return (
            <Fragment key={crumb.to ?? index}>
              <BreadcrumbItem>
                {last || !crumb.to ? (
                  <BreadcrumbPage>{crumb.label}</BreadcrumbPage>
                ) : (
                  <BreadcrumbLink render={<Link to={crumb.to} />}>{crumb.label}</BreadcrumbLink>
                )}
              </BreadcrumbItem>
              {!last && <BreadcrumbSeparator />}
            </Fragment>
          )
        })}
      </BreadcrumbList>
    </Breadcrumb>
  )
}
