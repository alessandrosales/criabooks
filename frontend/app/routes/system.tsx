import { Trans } from "react-i18next"

import type { RouteHandle } from "~/features/shell/crumbs"
import { SystemPage } from "~/features/system/SystemPage"

export const handle: RouteHandle = {
  crumbs: () => [{ label: <Trans i18nKey="app.nav.system" />, to: "/system" }],
}

export function meta() {
  return [{ title: "Sistema · Book Studio" }]
}

export default SystemPage
