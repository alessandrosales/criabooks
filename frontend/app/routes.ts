import { index, layout, type RouteConfig, route } from "@react-router/dev/routes"

export default [
  layout("routes/shell.tsx", [
    index("routes/library.tsx"),
    route("new", "routes/new.tsx"),
    route("system", "routes/system.tsx"),
    route("settings", "routes/settings.tsx"),
    route("p/:id", "routes/publication.tsx", [
      index("routes/publication-index.tsx"),
      route(":stage", "routes/publication-stage.tsx"),
    ]),
    route("*", "routes/not-found.tsx"),
  ]),
] satisfies RouteConfig
