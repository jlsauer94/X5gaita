import { test, expect } from '@playwright/test'

test('unconfigured accounts are explicit and do not fake login', async ({ page }, info) => {
  await page.goto('/#account')
  await expect(page.getByRole('heading', { name: 'Supabase ainda não configurado' })).toBeVisible()
  await expect(page.getByRole('textbox', { name: 'E-mail' })).toHaveCount(0)
  await expect(page.getByText('Nenhuma conta foi criada.')).toBeVisible()
  await page.getByText('O que precisa ser configurado?').click()
  await expect(page.getByText('URL do projeto e chave pública publishable')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  )
  await page.screenshot({ path: info.outputPath('account-setup.png'), fullPage: true })
})

test('non-demo environment opens accounts without fetching synthetic matches', async ({ page }) => {
  let demoRequests = 0
  await page.route('**/api/v1/version', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ demo_available: false, auth_available: false }),
    }),
  )
  await page.route('**/api/v1/demo/dataset', (route) => {
    demoRequests++
    return route.fulfill({ status: 404 })
  })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Supabase ainda não configurado' })).toBeVisible()
  await expect(page.getByText('Partidas disputadas')).toHaveCount(0)
  await expect(
    page.getByRole('navigation').getByRole('button', { name: 'Jogadores' }),
  ).toBeDisabled()
  expect(demoRequests).toBe(0)
})
