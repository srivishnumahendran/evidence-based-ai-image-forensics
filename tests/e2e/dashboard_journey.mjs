// Real browser journey through the TraceLens dashboard using the installed Google Chrome.
// Usage: npm --prefix tests/e2e ci && node tests/e2e/dashboard_journey.mjs <baseUrl> <sampleImage> <outDir>
import { chromium } from 'playwright-core'
import fs from 'node:fs'
import path from 'node:path'

const [base, sample, out] = process.argv.slice(2)
fs.mkdirSync(out, { recursive: true })
const results = []
const check = (name, ok, detail = '') => { results.push({ name, ok, detail }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  — ' + detail : ''}`) }

const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
const consoleMsgs = [], pageErrors = [], failedReqs = [], badResponses = []
page.on('console', m => { if (['error', 'warning'].includes(m.type())) consoleMsgs.push(`${m.type()}: ${m.text()}`) })
page.on('pageerror', e => pageErrors.push(String(e)))
page.on('requestfailed', r => failedReqs.push(`${r.method()} ${r.url()} ${r.failure()?.errorText}`))
page.on('response', r => { if (r.status() >= 400) badResponses.push(`${r.status()} ${r.request().method()} ${r.url()}`) })

// 1. Page load
const resp = await page.goto(base, { waitUntil: 'networkidle' })
check('page loads', resp.status() === 200, `HTTP ${resp.status()}`)
check('title / heading rendered', (await page.locator('h1').innerText()) === 'AI Image Forensics')
check('analyse button disabled before upload', await page.locator('.primary-button').isDisabled())
check('VLM toggle off by default', !(await page.locator('.vlm-toggle input').isChecked()))
await page.screenshot({ path: path.join(out, '01_initial.png'), fullPage: true })

// 2. Upload + preview
await page.locator('input[type=file]').setInputFiles(sample)
await page.locator('img[alt="Original uploaded image"]').waitFor()
const previewSrc = await page.locator('img[alt="Original uploaded image"]').getAttribute('src')
check('preview shown (blob URL)', previewSrc.startsWith('blob:'), previewSrc.slice(0, 30))
check('file name shown in dropzone', (await page.locator('.upload-description strong').innerText()) === path.basename(sample))
check('analyse button enabled after upload', await page.locator('.primary-button').isEnabled())

// 3. Loading state
const t0 = Date.now()
const analyzeResp = page.waitForResponse(r => r.url().endsWith('/api/analyze'))
await page.locator('.primary-button').click()
await page.locator('.primary-button .spinner').waitFor({ timeout: 2000 })
check('loading state: spinner + "Analysing..." + disabled', (await page.locator('.primary-button').innerText()).includes('Analysing') && await page.locator('.primary-button').isDisabled())
await page.screenshot({ path: path.join(out, '02_loading.png') })
const r1 = await analyzeResp
const body = await r1.json()
await page.locator('.metric-primary .metric-main', { hasText: body.verdict }).waitFor()
const roundTrip = Date.now() - t0
check('analyze request 200', r1.status() === 200, `round trip in browser ${roundTrip} ms`)

// 4. Rendered result
const verdict = await page.locator('.metric-primary .metric-main').innerText()
const caption = await page.locator('.metric-primary .metric-caption').innerText()
check('verdict rendered', verdict === 'AI-generated', verdict)
check('score caption rendered', caption.includes('96.7%'), caption)
const regionsText = await page.locator('.metric').nth(2).locator('.metric-main').innerText()
check('evidence region count rendered', regionsText.replace(/\s+/g, ' ').trim() === '1 region', regionsText)
check('top artifact category rendered', (await page.locator('.category-metric').innerText()).length > 0, await page.locator('.category-metric').innerText())
check('7 artifact rows', (await page.locator('.artifact-row').count()) === 7)
check('header badge "CV only"', (await page.locator('.header-badge').innerText()) === 'CV only')
const overlay = page.locator('img[alt="Model-selected evidence overlay"]')
check('evidence overlay image is data:image/png', (await overlay.getAttribute('src')).startsWith('data:image/png'))
check('evidence overlay image decoded', await overlay.evaluate(img => img.complete && img.naturalWidth > 0), `${await overlay.evaluate(i => i.naturalWidth + 'x' + i.naturalHeight)}`)
await page.screenshot({ path: path.join(out, '03_result.png'), fullPage: true })

for (const [label, expectSel] of [['Probability map', '.probability-scale'], ['Region outlines', '.boundary-caption'], ['Unaltered crop', 'img[alt="Unaltered evidence crop"]']]) {
  await page.getByRole('button', { name: label }).click()
  await page.locator(expectSel).waitFor({ timeout: 3000 })
  const ok = await page.locator('.image-panel').nth(1).locator('img').evaluate(img => img.complete && img.naturalWidth > 0)
  check(`evidence view "${label}" renders`, ok)
  await page.screenshot({ path: path.join(out, `04_view_${label.replace(/\s+/g, '_').toLowerCase()}.png`) })
}
await page.getByRole('button', { name: 'Overlay' }).click()
await page.getByRole('button', { name: 'Compare' }).click()
check('compare slider view opens', await page.locator('.view-switch .active').innerText() === 'Compare')
await page.getByRole('button', { name: 'Side by side' }).click()
const reportHeads = await page.locator('.report-paragraph h3').allInnerTexts()
check('report sections rendered', reportHeads.length >= 3, reportHeads.join(' | '))
const vlmDefault = await page.locator('.vlm-answer').innerText()
check('VLM card (VLM off)', vlmDefault.length > 0, vlmDefault)

// 5. VLM requested on a server where it is disabled
await page.locator('.vlm-toggle input').check()
await page.locator('.primary-button').click()
const r2 = await page.waitForResponse(r => r.url().endsWith('/api/analyze'))
const body2 = await r2.json()
await page.locator('.metric-primary .metric-main', { hasText: 'AI-generated' }).waitFor()
await page.waitForTimeout(300)
const vlmText = await page.locator('.vlm-answer').innerText()
check('API returned vlm_error when VLM requested', !!body2.vlm_error, body2.vlm_error)
check('disabled-VLM reason shown on VLM card', vlmText.toLowerCase().includes('disabled'), vlmText)
await page.locator('#vlm').screenshot({ path: path.join(out, '05_vlm_requested.png') })
await page.locator('.vlm-toggle input').uncheck()

// 6. Invalid uploads
await page.locator('input[type=file]').setInputFiles({ name: 'notes.txt', mimeType: 'text/plain', buffer: Buffer.from('hello') })
let err = await page.locator('.error-message').innerText()
check('client rejects .txt', err.includes('PNG, JPG or WebP'), err)
await page.locator('input[type=file]').setInputFiles({ name: 'corrupt.png', mimeType: 'image/png', buffer: Buffer.from('not really a png') })
check('error cleared on new valid-type file', (await page.locator('.error-message').count()) === 0)
await page.locator('.primary-button').click()
await page.locator('.error-message').waitFor()
err = await page.locator('.error-message').innerText()
check('server error for corrupt PNG shown', err.includes('Cannot decode'), err)
check('button usable again after error', await page.locator('.primary-button').isEnabled())
await page.screenshot({ path: path.join(out, '06_invalid_corrupt.png') })
await page.locator('input[type=file]').setInputFiles({ name: 'empty.png', mimeType: 'image/png', buffer: Buffer.alloc(0) })
await page.locator('.primary-button').click()
await page.locator('.error-message', { hasText: 'empty' }).waitFor({ timeout: 10000 }).catch(() => {})
err = await page.locator('.error-message').innerText().catch(() => '')
check('server error for empty file shown', err.includes('empty'), err)
await page.locator('input[type=file]').setInputFiles({ name: 'big.png', mimeType: 'image/png', buffer: Buffer.alloc(21 * 1024 * 1024) })
err = await page.locator('.error-message').innerText()
check('client rejects >20MB', err.includes('20 MB'), err)
await page.getByRole('button', { name: 'Clear' }).click().catch(() => {})

// 7. Mobile viewport smoke
await page.setViewportSize({ width: 390, height: 844 })
await page.screenshot({ path: path.join(out, '07_mobile.png'), fullPage: false })

// Console / network
const expected400 = badResponses.filter(s => /^(400|413|415) POST .*\/api\/analyze$/.test(s))
const unexpected = badResponses.filter(s => !expected400.includes(s))
check('no uncaught page errors', pageErrors.length === 0, pageErrors.join(' | '))
check('no failed network requests', failedReqs.length === 0, failedReqs.join(' | '))
check('no unexpected HTTP errors (only the deliberate invalid uploads)', unexpected.length === 0, `deliberate=${expected400.length}; unexpected=${unexpected.join(' | ')}`)
const unexpectedConsole = consoleMsgs.filter(m => !/Failed to load resource: the server responded with a status of 40[0-9]/.test(m))
check('no unexpected console errors/warnings', unexpectedConsole.length === 0, `all console: ${JSON.stringify(consoleMsgs)}`)

fs.writeFileSync(path.join(out, 'results.json'), JSON.stringify({ base, results, consoleMsgs, pageErrors, failedReqs, badResponses, roundTripMs: roundTrip }, null, 2))
await browser.close()
const failed = results.filter(r => !r.ok).length
console.log(`\n${results.length - failed}/${results.length} passed`)
process.exit(failed ? 1 : 0)
