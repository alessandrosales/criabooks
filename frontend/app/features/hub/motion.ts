import { useGSAP } from "@gsap/react"
import gsap from "gsap"
import type { RefObject } from "react"

gsap.registerPlugin(useGSAP)

/**
 * The one authored moment of every hub: the headline rises line by line, then the
 * decision cards follow in order. Content is visible by default (from-tweens only run
 * when motion is allowed), and it replays when `key` changes (a new stage).
 */
export function useHubEntrance(scope: RefObject<HTMLElement | null>, key: string) {
  useGSAP(
    () => {
      const mm = gsap.matchMedia()
      mm.add("(prefers-reduced-motion: no-preference)", () => {
        const tl = gsap.timeline({ defaults: { ease: "expo.out", duration: 0.9 } })
        tl.from("[data-hub-line]", {
          yPercent: 110,
          opacity: 0,
          stagger: 0.08,
          clearProps: "transform,opacity",
        })
          .from(
            "[data-hub-lede]",
            { y: 12, opacity: 0, duration: 0.6, clearProps: "transform,opacity" },
            "<0.25",
          )
          .from(
            "[data-hub-card]",
            {
              y: 28,
              opacity: 0,
              filter: "blur(6px)",
              stagger: 0.07,
              clearProps: "transform,opacity,filter",
            },
            "<0.1",
          )
      })
      return () => mm.revert()
    },
    { scope, dependencies: [key], revertOnUpdate: true },
  )
}
