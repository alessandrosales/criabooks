import { cn } from "~/lib/utils"

type BrandVariant = "horizontal" | "vertical" | "symbol" | "wordmark"
type BrandTone = "default" | "light"

const SRC: Record<BrandVariant, Record<BrandTone, string>> = {
  horizontal: {
    default: "/brand/criabooks-logo-horizontal.png",
    light: "/brand/criabooks-logo-horizontal-light.png",
  },
  vertical: {
    default: "/brand/criabooks-logo-vertical.png",
    light: "/brand/criabooks-logo-vertical-light.png",
  },
  symbol: {
    default: "/brand/criabooks-symbol.png",
    light: "/brand/criabooks-symbol-light.png",
  },
  wordmark: {
    default: "/brand/criabooks-wordmark.png",
    light: "/brand/criabooks-wordmark-light.png",
  },
}

export function BrandMark({
  variant = "horizontal",
  tone = "default",
  alt = "Criabooks",
  decorative = false,
  className,
}: {
  variant?: BrandVariant
  tone?: BrandTone
  alt?: string
  decorative?: boolean
  className?: string
}) {
  return (
    <img
      src={SRC[variant][tone]}
      alt={decorative ? "" : alt}
      aria-hidden={decorative || undefined}
      draggable={false}
      className={cn("select-none object-contain", className)}
    />
  )
}
