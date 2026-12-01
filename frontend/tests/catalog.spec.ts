import { test, expect } from '@playwright/test'

test('admin catalog UI with controlled session and API fixtures', async ({ page }, info) => {
  // UI fixture only. Cryptographic authorization is tested separately against the real backend.
  const id = '00000000-0000-4000-8000-000000000004'
  const now = Math.floor(Date.now() / 1000)
  const access = [
    Buffer.from(JSON.stringify({ alg: 'RS256', typ: 'JWT' })).toString('base64url'),
    Buffer.from(
      JSON.stringify({ sub: id, exp: now + 3600, iat: now, role: 'authenticated' }),
    ).toString('base64url'),
    'invalid-test-signature',
  ].join('.')
  await page.addInitScript(
    ({ id, access, now }) => {
      localStorage.setItem(
        'nqs-auth-session',
        JSON.stringify({
          access_token: access,
          refresh_token: 'synthetic-refresh',
          token_type: 'bearer',
          expires_in: 3600,
          expires_at: now + 3600,
          user: {
            id,
            email: 'fixture@example.invalid',
            aud: 'authenticated',
            app_metadata: { provider: 'email' },
            user_metadata: {},
            created_at: '2026-01-01T00:00:00Z',
          },
        }),
      )
    },
    { id, access, now },
  )
  await page.route('https://test.supabase.co/**', (route) => route.abort())
  let rows: Record<string, unknown>[] = []
  await page.route('**/api/v1/**', async (route) => {
    const path = new URL(route.request().url()).pathname
    let body: unknown = []
    if (path.endsWith('/version')) body = { demo_available: false, auth_available: true }
    else if (path.endsWith('/auth/config'))
      body = {
        enabled: true,
        supabase_url: 'https://test.supabase.co',
        publishable_key: 'sb_publishable_ui_fixture',
      }
    else if (path.endsWith('/auth/me'))
      body = {
        user_id: id,
        email: 'fixture@example.invalid',
        display_name: 'Administrador de teste',
        avatar_color: '#DC4242',
        role: 'ADMIN',
        status: 'APPROVED',
        player_id: null,
        created_at: '2026-01-01T00:00:00Z',
      }
    else if (path === '/api/v1/admin/catalog' && route.request().method() === 'POST') {
      const input = route.request().postDataJSON()
      rows = [{ id, display_name: input.display_name, active: input.active, revision: 1 }]
      body = rows[0]
    } else if (path.includes('/admin/catalog/')) body = rows
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(body),
    })
  })
  await page.goto('/#account')
  await expect(page.getByRole('heading', { name: 'Cadastros do grupo' })).toBeVisible()
  await page.getByRole('button', { name: 'Novo registro' }).click()
  await page.getByLabel('Nome', { exact: true }).fill('Jogador de teste')
  await page.screenshot({ path: info.outputPath('catalog-editor.png'), fullPage: true })
  await page.getByRole('button', { name: 'Salvar registro' }).click()
  await expect(page.getByRole('strong').filter({ hasText: 'Jogador de teste' })).toBeVisible()
  await page.getByRole('button', { name: 'Partidas', exact: true }).last().click()
  await expect(page.getByText(/Partidas são rascunhos privados/)).toBeVisible()
  await page.getByRole('button', { name: 'Auditoria', exact: true }).click()
  await expect(page.getByRole('button', { name: 'Novo registro' })).toHaveCount(0)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
})
