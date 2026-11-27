import { Add01Icon, Book02Icon, LibraryIcon, ServerStack01Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useTranslation } from "react-i18next"
import { Link, useLocation, useParams } from "react-router"

import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuBadge,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
} from "~/components/ui/sidebar"
import { useKindMap } from "~/features/kinds/queries"
import { usePublication, useSetStage } from "~/features/publication/queries"

const NAV = [
  { to: "/", key: "app.nav.library", icon: LibraryIcon, exact: true },
  { to: "/new", key: "library.new", icon: Add01Icon, exact: true },
  { to: "/system", key: "app.nav.system", icon: ServerStack01Icon, exact: false },
] as const

export function AppSidebar() {
  const { t } = useTranslation()
  const { pathname } = useLocation()
  const { id } = useParams()

  return (
    <Sidebar collapsible="icon">
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton size="lg" render={<Link to="/" />}>
              <HugeiconsIcon icon={Book02Icon} strokeWidth={2} />
              <span className="font-heading font-semibold">{t("app.name")}</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>{t("app.nav.title")}</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              {NAV.map((item) => (
                <SidebarMenuItem key={item.to}>
                  <SidebarMenuButton
                    tooltip={t(item.key)}
                    isActive={item.exact ? pathname === item.to : pathname.startsWith(item.to)}
                    render={<Link to={item.to} />}
                  >
                    <HugeiconsIcon icon={item.icon} strokeWidth={2} />
                    <span>{t(item.key)}</span>
                  </SidebarMenuButton>
                </SidebarMenuItem>
              ))}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
        {id && <PublicationStages id={id} />}
      </SidebarContent>
      <SidebarRail />
    </Sidebar>
  )
}

/** Stages of the open publication: only those its Kind uses (ADR-0014). */
function PublicationStages({ id }: { id: string }) {
  const { t } = useTranslation()
  const { stage: currentRoute } = useParams()
  const { data: pub } = usePublication(id)
  const kinds = useKindMap()
  const setStage = useSetStage(id)
  if (!pub) return null
  const stages = kinds[pub.kind]?.stages ?? [pub.current_stage]

  return (
    <SidebarGroup>
      <SidebarGroupLabel className="truncate">{pub.title}</SidebarGroupLabel>
      <SidebarGroupContent>
        <SidebarMenu aria-label={t("stages.nav")}>
          {stages.map((stage, index) => (
            <SidebarMenuItem key={stage}>
              <SidebarMenuButton
                tooltip={t(`stages.${stage}`)}
                isActive={currentRoute === stage}
                render={
                  <Link
                    to={`/p/${id}/${stage}`}
                    onClick={() => stage !== pub.current_stage && setStage.mutate(stage)}
                  />
                }
              >
                <span className="flex size-4 items-center justify-center font-mono text-xs tabular-nums">
                  {index + 1}
                </span>
                <span>{t(`stages.${stage}`)}</span>
              </SidebarMenuButton>
              {stage === pub.current_stage && currentRoute !== stage && (
                <SidebarMenuBadge>•</SidebarMenuBadge>
              )}
            </SidebarMenuItem>
          ))}
        </SidebarMenu>
      </SidebarGroupContent>
    </SidebarGroup>
  )
}
