import { Cancel01Icon, LinkSquare02Icon, ZoomInAreaIcon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type ReactNode, useState } from "react"
import { useTranslation } from "react-i18next"

import { Button, buttonVariants } from "~/components/ui/button"
import { Dialog, DialogClose, DialogContent, DialogTitle } from "~/components/ui/dialog"
import { cn } from "~/lib/utils"

/** Full-screen view of one image, with its caption and a link to the original file. */
export function ImageLightbox({
  src,
  alt,
  open,
  onOpenChange,
}: {
  src: string
  alt: string
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent
        showCloseButton={false}
        className="flex max-h-[96vh] w-auto max-w-[96vw] flex-col gap-3 bg-ink p-3 text-white ring-0 sm:max-w-[96vw]"
      >
        <div className="flex items-center justify-between gap-3 px-1">
          <DialogTitle className="truncate font-medium text-sm text-white">
            {alt || t("lightbox.image")}
          </DialogTitle>
          <div className="flex shrink-0 items-center gap-1">
            <a
              href={src}
              target="_blank"
              rel="noreferrer"
              className={cn(
                buttonVariants({ variant: "ghost", size: "sm" }),
                "text-white hover:bg-white/10 hover:text-white",
              )}
            >
              <HugeiconsIcon icon={LinkSquare02Icon} size={15} strokeWidth={2} aria-hidden />
              {t("lightbox.original")}
            </a>
            <DialogClose
              render={
                <Button
                  variant="ghost"
                  size="icon-sm"
                  className="text-white hover:bg-white/10 hover:text-white"
                />
              }
            >
              <HugeiconsIcon icon={Cancel01Icon} size={16} strokeWidth={2} aria-hidden />
              <span className="sr-only">{t("lightbox.close")}</span>
            </DialogClose>
          </div>
        </div>
        <div className="flex min-h-0 items-center justify-center overflow-auto bg-white">
          <img src={src} alt={alt} className="max-h-[86vh] max-w-full object-contain" />
        </div>
      </DialogContent>
    </Dialog>
  )
}

/**
 * An image that opens in the lightbox when clicked. ``children`` replaces the default
 * <img> when the thumbnail needs its own markup.
 */
export function ZoomableImage({
  src,
  alt,
  className,
  buttonClassName,
  children,
}: {
  src: string
  alt: string
  className?: string
  buttonClassName?: string
  children?: ReactNode
}) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-label={t("lightbox.open", { name: alt })}
        className={cn(
          "group/zoom relative block w-full cursor-zoom-in outline-none focus-visible:ring-2 focus-visible:ring-ring/40",
          buttonClassName,
        )}
      >
        {children ?? <img src={src} alt={alt} loading="lazy" className={className} />}
        <span className="pointer-events-none absolute right-2 bottom-2 inline-flex size-7 items-center justify-center rounded-full bg-ink/75 text-white opacity-0 transition-opacity group-hover/zoom:opacity-100 group-focus-visible/zoom:opacity-100">
          <HugeiconsIcon icon={ZoomInAreaIcon} size={14} strokeWidth={2} aria-hidden />
        </span>
      </button>
      <ImageLightbox src={src} alt={alt} open={open} onOpenChange={setOpen} />
    </>
  )
}

/** A small "expand" button for thumbnails whose own click does something else. */
export function ZoomButton({
  src,
  alt,
  className,
}: {
  src: string
  alt: string
  className?: string
}) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  return (
    <>
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation()
          setOpen(true)
        }}
        aria-label={t("lightbox.open", { name: alt })}
        className={cn(
          "inline-flex size-7 items-center justify-center rounded-full bg-ink/75 text-white outline-none hover:bg-ink focus-visible:ring-2 focus-visible:ring-ring/40",
          className,
        )}
      >
        <HugeiconsIcon icon={ZoomInAreaIcon} size={14} strokeWidth={2} aria-hidden />
      </button>
      <ImageLightbox src={src} alt={alt} open={open} onOpenChange={setOpen} />
    </>
  )
}
