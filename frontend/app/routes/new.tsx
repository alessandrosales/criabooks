import { Trans } from "react-i18next"

import { NewPublicationPage } from "~/features/library/NewPublicationPage"
import { libraryCrumb, type RouteHandle } from "~/features/shell/crumbs"

export const handle: RouteHandle = {
  crumbs: () => [libraryCrumb, { label: <Trans i18nKey="create.title" /> }],
}

export function meta() {
  return [{ title: "Nova publicação · Book Studio" }]
}

export default NewPublicationPage
