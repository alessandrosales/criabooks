import { Button as ButtonPrimitive } from "@base-ui/react/button"
import { cva, type VariantProps } from "class-variance-authority"
import { cn } from "cn"

const buttonVariants = cva(
  "group/button inline-flex shrink-0 cursor-pointer items-center justify-center rounded-full border border-transparent text-sm font-medium whitespace-nowrap transition-[background-color,color,border-color,transform] duration-200 ease-out outline-none select-none hover:-translate-y-px focus-visible:ring-2 focus-visible:ring-ring/60 active:translate-y-px disabled:pointer-events-none disabled:opacity-45 aria-invalid:border-destructive [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4",
  {
    variants: {
      variant: {
        default: "bg-primary text-primary-foreground hover:bg-[color-mix(in_oklab,var(--primary)_86%,white)]",
        outline: "border-current/45 bg-transparent text-current hover:border-current hover:bg-[color-mix(in_oklab,currentColor_8%,transparent)]",
        secondary: "bg-secondary text-secondary-foreground hover:bg-[color-mix(in_oklab,var(--secondary)_90%,black)]",
        ghost: "bg-transparent text-current hover:bg-[color-mix(in_oklab,currentColor_10%,transparent)]",
        destructive: "bg-destructive/15 text-destructive hover:bg-destructive/25",
        link: "rounded-none px-0 text-current underline underline-offset-4 hover:no-underline",
      },
      size: {
        default: "h-11 gap-2 px-6 has-data-[icon=inline-end]:pr-5",
        xs: "h-8 gap-1.5 px-3.5 text-xs [&_svg:not([class*='size-'])]:size-3.5",
        sm: "h-9 gap-1.5 px-4 has-data-[icon=inline-end]:pr-3.5",
        lg: "h-13 gap-2 px-8 text-base has-data-[icon=inline-end]:pr-6",
        icon: "size-11",
        "icon-xs": "size-8 [&_svg:not([class*='size-'])]:size-3.5",
        "icon-sm": "size-9",
        "icon-lg": "size-13",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  },
)

function Button({
  className,
  variant = "default",
  size = "default",
  ...props
}: ButtonPrimitive.Props & VariantProps<typeof buttonVariants>) {
  return (
    <ButtonPrimitive
      data-slot="button"
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  )
}

export { Button, buttonVariants }
