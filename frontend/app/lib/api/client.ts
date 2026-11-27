import createClient from "openapi-fetch"

// `schema.d.ts` is generated from the backend OpenAPI document: `make api-types`.
import type { components, paths } from "./schema"

export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000"

export const api = createClient<paths>({ baseUrl: API_BASE_URL })

export type Schemas = components["schemas"]
export type ErrorBody = Schemas["ErrorOut"]

/** Error thrown by `unwrap`: carries the backend's message and per-field issues. */
export class ApiError extends Error {
  readonly status: number
  readonly issues: ErrorBody["issues"]

  constructor(status: number, body: Partial<ErrorBody> | undefined) {
    super(body?.message ?? `Erro ${status}`)
    this.name = "ApiError"
    this.status = status
    this.issues = body?.issues ?? []
  }
}

type FetchResult<T> = { data?: T; error?: unknown; response: Response }

/** openapi-fetch returns `{ data, error }`; queries and mutations want a value or a throw. */
export async function unwrap<T>(request: Promise<FetchResult<T>>): Promise<T> {
  const { data, error, response } = await request
  if (error !== undefined || !response.ok) {
    throw new ApiError(response.status, error as Partial<ErrorBody> | undefined)
  }
  return data as T
}

export function revisionUrl(revisionId: string): string {
  return `${API_BASE_URL}/api/assets/revisions/${encodeURIComponent(revisionId)}/content`
}
