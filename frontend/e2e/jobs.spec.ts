import { expect, test } from "@playwright/test"

test("a diagnostics job runs on the worker and streams progress over SSE", async ({ page }) => {
  await page.goto("/system")
  await expect(page.getByText("No ar")).toBeVisible()

  await page.getByLabel("Passos").fill("3")
  await page.getByLabel("Atraso por passo (ms)").fill("300")
  await page.getByRole("button", { name: "Rodar diagnóstico" }).click()
  await expect(page.getByText("Job enfileirado")).toBeVisible()

  const row = page.getByRole("listitem").filter({ hasText: "diagnostics.tick" }).first()
  // No polling in the UI: these states only appear if SSE delivers the worker's updates.
  await expect(row.getByText(/Passo \d de 3/)).toBeVisible({ timeout: 15_000 })
  await expect(row.getByText("Concluído")).toBeVisible({ timeout: 15_000 })
})

test("a long job can be paused, resumed and cancelled", async ({ page }) => {
  await page.goto("/system")
  await page.getByLabel("Passos").fill("50")
  await page.getByLabel("Atraso por passo (ms)").fill("400")
  await page.getByRole("button", { name: "Rodar diagnóstico" }).click()

  const row = page.getByRole("listitem").filter({ hasText: "diagnostics.tick" }).first()
  await expect(row.getByText("Rodando")).toBeVisible({ timeout: 15_000 })
  await row.getByRole("button", { name: "Pausar" }).click()
  await expect(row.getByText("Pausado")).toBeVisible({ timeout: 15_000 })
  await row.getByRole("button", { name: "Continuar" }).click()
  await expect(row.getByText("Rodando")).toBeVisible({ timeout: 15_000 })
  await row.getByRole("button", { name: "Cancelar" }).click()
  await expect(row.getByText("Cancelado")).toBeVisible({ timeout: 15_000 })
})
