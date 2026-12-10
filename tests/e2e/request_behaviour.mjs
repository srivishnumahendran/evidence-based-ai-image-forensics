// Regression tests for request handling in the TraceLens UI: stale responses, image replacement,
// "stop waiting", client timeout, busy/rate-limited (429) and network failures.
//   node tests/e2e/request_behaviour.mjs <baseUrl> <imageA> <imageB> <outDir>
// imageA must be "Flagged as AI-generated" and imageB "Not flagged as AI-generated" (the saved baseline images).
// Responses are delayed or replaced in the browser with Playwright routing; 4 real analyses run.
import { chromium } from 'playwright-core'
import fs from 'node:fs'
import path from 'node:path'

const [base, imageA, imageB, out] = process.argv.slice(2)
if (!out) { console.error('usage: request_behaviour.mjs <baseUrl> <imageA> <imageB> <outDir>'); process.exit(2) }
fs.mkdirSync(out, { recursive: true })
const results = []
const check = (name, ok, detail = '') => { results.push({ name, ok: !!ok, detail }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  — ' + detail : ''}`) }
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const pageErrors = []

async function freshPage({ clock = false } = {}) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } })
  const page = await context.newPage()
  page.on('pageerror', e => pageErrors.push(String(e)))
  if (clock) await page.clock.install()
  await page.goto(base, { waitUntil: 'domcontentloaded' })
  await page.getByTestId('server-status').filter({ hasText: 'Ready' }).waitFor({ timeout: 120_000 })
  return page
}
const verdictText = async page => (await page.getByTestId('verdict').count()) ? page.getByTestId('verdict').innerText() : null

// 1. Replace the image while a request is in flight; the late response must be discarded.
{
  const page = await freshPage()
  let served = 0
  await page.route('**/api/analyze', async route => { await sleep(2500); served += 1; await route.continue() })
  await page.getByTestId('file-input').setInputFiles(imageA)
  await page.getByTestId('analyse').click()
  await sleep(300)
  await page.getByTestId('file-input').setInputFiles(imageB)
  await sleep(5000) // old response arrives meanwhile
  check('late response for a replaced image is not shown', served === 1 && (await verdictText(page)) === null,
    `server answered ${served} request(s); verdict shown: ${await verdictText(page)}`)
  check('replacement image is selected and ready', (await page.getByTestId('file-name').innerText()) === path.basename(imageB) && await page.getByTestId('analyse').isEnabled())
  await page.context().close()
}

// 2. Replace and analyse again: only the newest result may appear, even if the older one is slower.
{
  const page = await freshPage()
  let call = 0
  await page.route('**/api/analyze', async route => { call += 1; await sleep(call === 1 ? 4000 : 0); await route.continue() })
  await page.getByTestId('file-input').setInputFiles(imageA)
  await page.getByTestId('analyse').click()
  await sleep(300)
  await page.getByTestId('file-input').setInputFiles(imageB)
  await page.getByTestId('analyse').click()
  await page.getByTestId('verdict').waitFor({ timeout: 30_000 })
  const first = await verdictText(page)
  await sleep(6000) // the older, slower request completes now
  const later = await verdictText(page)
  check('newest image result shown (not flagged)', first === 'Not flagged as AI-generated', first)
  check('older slow response did not overwrite it', later === 'Not flagged as AI-generated', later)
  await page.screenshot({ path: path.join(out, 'replace_and_reanalyse.png') })
  await page.context().close()
}

// 3. Stop waiting: the UI stops, says the server may still finish, and ignores the late result.
{
  const page = await freshPage()
  await page.route('**/api/analyze', async route => { await sleep(2500); await route.continue().catch(() => {}) })
  await page.getByTestId('file-input').setInputFiles(imageA)
  await page.getByTestId('analyse').click()
  await page.getByTestId('cancel').click()
  const message = await page.getByTestId('run-stopped').innerText()
  check('stop waiting shows an honest message', /server may still finish/i.test(message) && !/cancelled on the server|stopped the server/i.test(message), message)
  check('analyse available again after stopping', await page.getByTestId('analyse').isEnabled())
  await sleep(4500)
  check('no result appears after stopping', (await verdictText(page)) === null)
  await page.screenshot({ path: path.join(out, 'stopped.png') })
  await page.context().close()
}

// 4. Client timeout (clock fast-forwarded; the request is held and never answered).
{
  const page = await freshPage({ clock: true })
  await page.route('**/api/analyze', () => { /* hold forever */ })
  await page.getByTestId('file-input').setInputFiles(imageA)
  await page.getByTestId('analyse').click()
  await page.getByTestId('run-status').waitFor()
  await page.clock.fastForward(121_000)
  const message = await page.getByTestId('run-stopped').innerText({ timeout: 5000 }).catch(() => '')
  check('timeout after 120 s with a clear message', message.includes('No response after 120 s') && /may still be processing/.test(message), message)
  await page.context().close()
}

// 5. Busy server (429 + Retry-After) and network failure.
{
  const page = await freshPage()
  await page.route('**/api/analyze', route => route.fulfill({ status: 429, headers: { 'Retry-After': '5', 'Content-Type': 'application/json' },
    body: JSON.stringify({ detail: 'The server is busy analysing other images. Please retry in a few seconds.' }) }))
  await page.getByTestId('file-input').setInputFiles(imageA)
  await page.getByTestId('analyse').click()
  const busy = await page.getByTestId('run-error').innerText()
  check('429 busy message with retry hint', busy.includes('busy') && busy.includes('Try again in about 5 s'), busy)
  await page.unroute('**/api/analyze')
  await page.route('**/api/analyze', route => route.abort('failed'))
  await page.getByTestId('analyse').click()
  await page.getByTestId('run-error').filter({ hasText: 'Could not reach' }).waitFor({ timeout: 5000 }).catch(() => {})
  const network = await page.getByTestId('run-error').innerText()
  check('network failure message', network.includes('Could not reach the server'), network)
  await page.context().close()
}

check('no uncaught page errors', pageErrors.length === 0, pageErrors.join(' | '))
fs.writeFileSync(path.join(out, 'request_behaviour.json'), JSON.stringify({ base, results, pageErrors }, null, 2))
await browser.close()
const failed = results.filter(r => !r.ok).length
console.log(`\n${results.length - failed}/${results.length} passed`)
process.exit(failed ? 1 : 0)
