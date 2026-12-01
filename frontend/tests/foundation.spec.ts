import { test, expect } from '@playwright/test'

test('demo navigation, search, sorting, match details and filters', async ({ page }, testInfo) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'O jogo acaba.' })).toBeVisible()
  await expect(page.getByText('Você está explorando uma demonstração.')).toBeVisible()
  await expect(page.getByText('Partidas disputadas')).toBeVisible()
  await page.keyboard.press('/')
  await expect(page.getByRole('textbox', { name: 'Buscar jogador ou alias' })).toBeFocused()
  await page.keyboard.press('Tab')
  await page.screenshot({ path: testInfo.outputPath('overview.png'), fullPage: true })
  await page.getByRole('button', { name: 'Ver jogadores' }).click()
  await page.getByRole('textbox', { name: 'Buscar jogador ou alias' }).fill('Void Fox')
  await expect(page.getByRole('button', { name: /VoidFox/ })).toBeVisible()
  await expect(page.getByRole('button', { name: /Nebula/ })).toHaveCount(0)
  await page.getByRole('button', { name: /VoidFox/ }).click()
  await expect(page.getByRole('heading', { name: 'VoidFox', exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Fechar perfil' }).click()
  await page.getByRole('textbox', { name: 'Buscar jogador ou alias' }).fill('')
  await page.getByRole('button', { name: 'Partidas', exact: true }).click()
  await expect(page.getByRole('columnheader', { name: 'Partidas' })).toHaveAttribute(
    'aria-sort',
    'descending',
  )
  await page.getByRole('button', { name: 'Partidas', exact: true }).click()
  await expect(page.getByRole('columnheader', { name: 'Partidas' })).toHaveAttribute(
    'aria-sort',
    'ascending',
  )
  if (testInfo.project.name === 'mobile')
    await page.getByRole('button', { name: 'Abrir menu' }).click()
  await page
    .getByRole('navigation')
    .getByRole('button', { name: /Partidas/ })
    .click()
  await page.getByLabel('Filtrar vencedor').selectOption('radiant')
  await expect(page.getByText('Dire venceu')).toHaveCount(0)
  const opener = page.getByRole('button', { name: /NQS #/ }).first()
  await opener.click()
  await expect(page.getByRole('dialog')).toBeVisible()
  await expect(page.getByRole('dialog').getByRole('row')).toHaveCount(12)
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(opener).toBeFocused()
  await expect(page.getByText(/Página 1 de/)).toBeVisible()
  await page.getByRole('button', { name: 'Próxima' }).click()
  await expect(page.getByText(/Página 2 de/)).toBeVisible()
  if (testInfo.project.name === 'mobile')
    await page.getByRole('button', { name: 'Abrir menu' }).click()
  await page.getByRole('navigation').getByRole('button', { name: 'Heróis' }).click()
  await page.getByLabel('Filtrar atributo').selectOption('Agilidade')
  await expect(page.getByRole('heading', { name: 'Axe', exact: true })).toHaveCount(0)
  await expect(page.getByRole('heading', { name: 'Juggernaut' })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  )
  expect(errors).toEqual([])
})

test('error state is honest and retry recovers', async ({ page }) => {
  await page.route('**/api/v1/demo/dataset', (route) => route.fulfill({ status: 503, body: '{}' }))
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Não foi possível conectar' })).toBeVisible()
  await expect(page.getByText('Partidas disputadas')).toHaveCount(0)
  await page.unroute('**/api/v1/demo/dataset')
  await page.getByRole('button', { name: 'Tentar novamente' }).click()
  await expect(page.getByText('Partidas disputadas')).toBeVisible()
})
