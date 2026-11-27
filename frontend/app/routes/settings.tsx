import { Trans } from "react-i18next"

import { SettingsPage } from "~/features/settings/SettingsPage"
import type { RouteHandle } from "~/features/shell/crumbs"

export const handle: RouteHandle = {
  crumbs: () => [{ label: <Trans i18nKey="settings.title" />, to: "/settings" }],
}

export function meta() {
  return [{ title: "Configurações · Book Studio" }]
}

export default SettingsPage
