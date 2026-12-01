import { test, expect } from '@playwright/test'

test('admin reviews, confirms and rolls back a manual import; maps Excel columns', async ({
  page,
}, info) => {
  // All API responses are controlled UI fixtures. No runtime authentication bypass exists.
  const id = '00000000-0000-4000-8000-000000000005'
  const now = Math.floor(Date.now() / 1000)
  const access = [
    Buffer.from(JSON.stringify({ alg: 'RS256' })).toString('base64url'),
    Buffer.from(JSON.stringify({ sub: id, exp: now + 3600, iat: now })).toString('base64url'),
    'invalid-fixture-signature',
  ].join('.')
  await page.addInitScript(
    ({ id, access, now }) => {
      localStorage.setItem(
        'nqs-auth-session',
        JSON.stringify({
          access_token: access,
          refresh_token: 'fixture-refresh',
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
  const players = Array.from({ length: 10 }, (_, i) => ({
    id: `player-${i}`,
    display_name: `Jogador ${i + 1}`,
    active: true,
  }))
  const heroes = players.map((_, i) => ({
    id: `hero-${i}`,
    display_name: `Herói ${i + 1}`,
    active: true,
  }))
  let batch: Record<string, unknown> | null = null
  let manualBody: Record<string, unknown> | null = null
  let excelMapping = ''
  await page.route('**/api/v1/**', async (route) => {
    const url = new URL(route.request().url())
    const path = url.pathname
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
        display_name: 'Admin fixture',
        avatar_color: '#DC4242',
        role: 'ADMIN',
        status: 'APPROVED',
        player_id: null,
        created_at: '2026-01-01T00:00:00Z',
      }
    else if (path.includes('/catalog/players')) body = players
    else if (path.includes('/catalog/heroes')) body = heroes
    else if (path.endsWith('/imports/manual')) {
      manualBody = route.request().postDataJSON()
      const match = (manualBody!.matches as Record<string, unknown>[])[0]
      batch = {
        id,
        source: 'json',
        status: 'PREVIEW',
        revision: 1,
        created_at: '2026-12-01T00:00:00Z',
        source_sha256: 'a'.repeat(64),
        rollback_reason: null,
        report: {
          digest: 'b'.repeat(64),
          errors: [],
          warnings: [],
          records: [
            {
              index: 0,
              payload: match,
              labels: {
                players: Object.fromEntries(players.map((p) => [p.id, p.display_name])),
                heroes: Object.fromEntries(heroes.map((h) => [h.id, h.display_name])),
              },
              coverage: { bans: false, draft: false, advanced: { gpm: 0 } },
            },
          ],
        },
      }
      body = batch
    } else if (path.endsWith('/confirm')) {
      batch = { ...batch, status: 'CONFIRMED', revision: 2 }
      body = batch
    } else if (path.endsWith('/rollback')) {
      batch = {
        ...batch,
        status: 'ROLLED_BACK',
        revision: 3,
        rollback_reason: route.request().postDataJSON().reason,
      }
      body = batch
    } else if (path.endsWith('/inspect'))
      body = {
        sheets: [
          {
            name: 'Histórico',
            rows: 10,
            columns: ['Minha partida', 'Meu jogador'],
            sample: [{ 'Minha partida': '1', 'Meu jogador': 'Jogador 1' }],
          },
        ],
        fields: ['ID_PARTIDA', 'JOGADOR'],
      }
    else if (path.endsWith('/excel')) {
      excelMapping = url.searchParams.get('mapping') ?? ''
      return route.fulfill({
        status: 422,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Planilha de teste incompleta.' }),
      })
    } else if (path.endsWith('/imports')) body = batch ? [batch] : []
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(body),
    })
  })
  await page.goto('/#account')
  const section = page.getByRole('region', { name: 'Importação de partidas' })
  await expect(section.getByRole('heading', { name: 'Importar partidas' })).toBeVisible()
  await section.getByLabel('ID interno').fill('manual-ui-1')
  await section.getByLabel('Início no fuso').fill('2026-11-30T20:00')
  await section.getByLabel('Duração em segundos').fill('2400')
  await section.getByLabel('Vencedor', { exact: true }).selectOption('radiant')
  for (let i = 0; i < 10; i++) {
    await section.getByLabel(`Jogador ${i + 1}`, { exact: true }).selectOption(`player-${i}`)
    await section.getByLabel(`Herói ${i + 1}`, { exact: true }).selectOption(`hero-${i}`)
    for (const field of ['kills', 'deaths', 'assists', 'net_worth'])
      await section
        .getByLabel(`${field} ${i + 1}`, { exact: true })
        .fill(field === 'net_worth' ? '1000' : '0')
  }
  await section.getByRole('button', { name: 'Gerar prévia manual' }).click()
  await expect(section.getByText(/1 partidas válidas · 0 erros/)).toBeVisible()
  expect(manualBody).toMatchObject({
    timezone: 'America/Cuiaba',
    matches: [
      {
        participants: expect.arrayContaining([
          {
            player_id: 'player-0',
            hero_id: 'hero-0',
            side: 'radiant',
            kills: 0,
            deaths: 0,
            assists: 0,
            net_worth: 1000,
          },
        ]),
      },
    ],
  })
  await section.getByText(/Partida 1 · manual-ui-1/).click()
  await page.screenshot({ path: info.outputPath('import-preview.png'), fullPage: true })
  await section.getByRole('button', { name: 'Confirmar lote revisado' }).click()
  await expect(section.getByRole('heading', { name: /CONFIRMED/ })).toBeVisible()
  await expect(
    section.getByRole('button', { name: 'Reverter lote e preservar histórico' }),
  ).toBeDisabled()
  await section.getByLabel('Justificativa').fill('Correção da planilha original')
  await section.getByRole('button', { name: 'Reverter lote e preservar histórico' }).click()
  await expect(section.getByRole('heading', { name: /ROLLED_BACK/ })).toBeVisible()
  await section.getByRole('button', { name: 'Planilha Excel' }).click()
  await section.locator('input[type=file]').setInputFiles({
    name: 'fixture.xlsx',
    mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    buffer: Buffer.from('UI fixture only'),
  })
  await section.getByRole('button', { name: 'Inspecionar colunas' }).click()
  await section.getByLabel('Coluna ID_PARTIDA').selectOption('Minha partida')
  await section.getByLabel('Coluna JOGADOR').selectOption('Meu jogador')
  await section.getByRole('button', { name: 'Gerar prévia da planilha' }).click()
  await expect(section.getByRole('alert')).toHaveText('Planilha de teste incompleta.')
  expect(JSON.parse(excelMapping)).toEqual({ ID_PARTIDA: 'Minha partida', JOGADOR: 'Meu jogador' })
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
})
