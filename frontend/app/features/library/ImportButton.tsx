import { Upload01Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useRef } from "react"
import { useTranslation } from "react-i18next"
import { useNavigate } from "react-router"
import { toast } from "sonner"

import { Button } from "~/components/ui/button"
import { cn } from "~/lib/utils"
import { useImportPublication } from "./queries"

/** Picks a book `.zip` exported by Book Studio and recreates it in the library. */
export function ImportButton({ className }: { className?: string }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const importBook = useImportPublication()
  const input = useRef<HTMLInputElement>(null)
  const label = importBook.isPending ? t("library.importingShort") : t("library.import")
  return (
    <>
      <input
        ref={input}
        type="file"
        accept=".zip,application/zip"
        className="hidden"
        onChange={(event) => {
          const file = event.target.files?.[0]
          event.target.value = ""
          if (!file) return
          const pending = toast.loading(t("library.importing", { name: file.name }))
          importBook.mutate(file, {
            onSuccess: (tree) =>
              toast.success(t("library.imported", { title: tree.title }), {
                id: pending,
                action: { label: t("library.open"), onClick: () => navigate(`/p/${tree.id}`) },
              }),
            onError: (e) => toast.error(e.message, { id: pending }),
          })
        }}
      />
      <Button
        variant="outline"
        size="sm"
        disabled={importBook.isPending}
        onClick={() => input.current?.click()}
        aria-label={label}
        title={t("library.importHint")}
        className={cn("shrink-0", className)}
      >
        <HugeiconsIcon icon={Upload01Icon} size={16} strokeWidth={2} aria-hidden />
        <span className="hidden sm:inline">{label}</span>
      </Button>
    </>
  )
}
