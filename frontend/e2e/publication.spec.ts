import { expect, test } from "@playwright/test"

test("create a word search, fill the briefing and delete it", async ({ page }) => {
  await page.goto("/")
  await expect(page.getByRole("heading", { name: "Biblioteca" })).toBeVisible()
  await page.getByRole("link", { name: "Nova publicação" }).first().click()

  // Submitting without a Kind is caught on the client.
  await page.getByRole("button", { name: "Criar e ir para o briefing" }).click()
  await expect(page.getByText("Escolha um Tipo.")).toBeVisible()

  await page.getByText("Caça-palavras", { exact: true }).click()
  await page.getByLabel("Título").fill("Frutas do Brasil")
  await page.getByRole("button", { name: "Criar e ir para o briefing" }).click()

  await expect(page).toHaveURL(/\/p\/[0-9a-f]{32}\/briefing$/)
  await expect(page.getByRole("heading", { name: "Frutas do Brasil" })).toBeVisible()

  // Puzzles have no Identity stage (ADR-0014).
  const stages = page.getByRole("list", { name: "Etapas" })
  await expect(stages.getByRole("link")).toHaveText([
    /Briefing/,
    /Roteiro/,
    /Páginas/,
    /Capa/,
    /Revisão/,
    /Exportação/,
  ])

  // Server-side validation shows up on the field.
  const briefing = page.locator("form").first()
  await briefing.getByRole("button", { name: "Salvar" }).click()
  await expect(briefing.getByText(/at least 1 item/i)).toBeVisible()

  await briefing.getByLabel("Temas").fill("frutas\nlegumes")
  await briefing.getByLabel("Dificuldade").click()
  await page.getByRole("option", { name: "Difícil" }).click()
  await briefing.getByRole("button", { name: "Salvar" }).click()
  await expect(page.getByText("Briefing salvo")).toBeVisible()

  // Saved values survive a reload.
  await page.reload()
  await expect(page.locator("form").first().getByLabel("Temas")).toHaveValue("frutas\nlegumes")
  await expect(page.locator("form").first().getByLabel("Dificuldade")).toHaveText(/Difícil/)

  // Stage navigation is remembered: /p/:id resumes where the author left.
  await stages.getByRole("link", { name: /Páginas/ }).click()
  await expect(page.getByText("Etapa em construção")).toBeVisible()
  const url = new URL(page.url())
  await page.goto(url.pathname.replace(/\/pages$/, ""))
  await expect(page).toHaveURL(/\/pages$/)

  await page
    .getByRole("navigation", { name: "breadcrumb" })
    .getByRole("link", { name: "Biblioteca" })
    .click()
  const card = page.getByRole("listitem").filter({ hasText: "Frutas do Brasil" })
  await expect(card.getByText("Caça-palavras")).toBeVisible()
  await card.getByRole("button", { name: "Excluir" }).click()
  await page.getByRole("alertdialog").getByRole("button", { name: "Excluir" }).click()
  await expect(page.getByText("Publicação excluída")).toBeVisible()
  await expect(page.getByText("Nenhuma publicação ainda.")).toBeVisible()
})
