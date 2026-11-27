import type { Schemas } from "./client"

export type Kind = Schemas["KindOut"]
export type KindSchemas = Schemas["KindSchemasOut"]
export type Publication = Schemas["PublicationOut"]
export type PublicationSummary = Schemas["PublicationSummaryOut"]
export type PublicationTree = Schemas["PublicationTreeOut"]
export type Job = Schemas["JobOut"]
export type JobStatus = Job["status"]
