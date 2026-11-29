import { AiMagicIcon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useState } from "react"
import { useTranslation } from "react-i18next"

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "~/components/ui/dialog"
import { Separator } from "~/components/ui/separator"
import { SidebarMenu, SidebarMenuButton, SidebarMenuItem } from "~/components/ui/sidebar"
import { cn } from "~/lib/utils"
import { AiModelForm, CodexConnect } from "./AiSettingsPanel"
import { useAiSettings } from "./queries"

/** Sidebar footer: which AI writes and draws every book, and the ChatGPT plan login. */
export function AiSidebarFooter() {
  const { t } = useTranslation()
  const settings = useAiSettings()
  const [open, setOpen] = useState(false)
  const data = settings.data
  const provider = data?.providers.find((p) => p.name === data.provider)
  const anyReady = data?.providers.some((p) => p.ready) ?? false
  const ready = provider ? provider.ready : anyReady
  const name = provider?.label ?? t("ai.auto")
  const model = data?.provider ? data.model || t("ai.defaultModel") : t("ai.autoShort")

  return (
    <>
      <SidebarMenu>
        <SidebarMenuItem>
          <SidebarMenuButton
            size="lg"
            tooltip={`${name} · ${model}`}
            onClick={() => setOpen(true)}
            className="border border-sidebar-border bg-surface"
          >
            <span className="relative grid size-8 shrink-0 place-items-center rounded-lg bg-deep/10 text-deep">
              <HugeiconsIcon icon={AiMagicIcon} size={16} strokeWidth={1.9} aria-hidden />
              <span
                aria-hidden
                className={cn(
                  "absolute -right-0.5 -bottom-0.5 size-2.5 rounded-full border-2 border-surface",
                  data === undefined ? "bg-muted" : ready ? "bg-emerald-500" : "bg-amber-500",
                )}
              />
            </span>
            <span className="flex min-w-0 flex-col text-left leading-tight">
              <span className="truncate text-xs font-medium text-ink">{name}</span>
              <span className="truncate text-[11px] text-ink-soft">
                {data === undefined ? t("common.loading") : ready ? model : t("ai.notReady")}
              </span>
            </span>
          </SidebarMenuButton>
        </SidebarMenuItem>
      </SidebarMenu>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-h-[92vh] overflow-y-auto sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>{t("ai.title")}</DialogTitle>
            <DialogDescription>{t("ai.description")}</DialogDescription>
          </DialogHeader>
          <CodexConnect />
          <Separator />
          <AiModelForm onSaved={() => setOpen(false)} />
        </DialogContent>
      </Dialog>
    </>
  )
}
