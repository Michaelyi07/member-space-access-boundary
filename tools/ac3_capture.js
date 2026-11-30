/* AC3: real mini-program walk — restricted entry -> pages/auth/index ->
 * authentication -> return to original page, with screenshots at each step.
 * Driven by miniprogram-automator against a live IDE automation endpoint.
 * Fails closed; emits one JSON line manifest on stdout.
 */
const automator = require('miniprogram-automator');
const path = require('path');
const fs = require('fs');

const ROOT = path.resolve(__dirname, '..');
const SHOTS = path.join(ROOT, 'evidence', 'mp_shots');
fs.mkdirSync(SHOTS, { recursive: true });

const ORIGINAL_QUERY = { entry_id: 'evt-secret-1', from: 'event_card', tab: 'detail' };
const qs = Object.keys(ORIGINAL_QUERY).map(k => k + '=' + encodeURIComponent(ORIGINAL_QUERY[k])).join('&');
// Entry page for the restricted cell; guest must be redirected to auth.
const ENTRY = '/pages/event/member-detail?identity=guest&' + qs;

(async () => {
  const mp = await automator.connect({ wsEndpoint: process.env.AUTOMATOR_WS || 'ws://127.0.0.1:9420' });
  const manifest = { environment: 'WeChat DevTools 2.02.2609231 (mini-program runtime), miniprogram-automator 0.13.0', frames: [] };
  const shot = async (page, name, note) => {
    const file = path.join(SHOTS, name);
    await mp.screenshot({ path: file });
    manifest.frames.push({ file: 'evidence/mp_shots/' + name, path: page.path,
                           query: page.query, note, bytes: fs.statSync(file).size });
  };
  try {
    // Step 1: guest taps restricted entry -> decision = auth_redirect.
    let page = await mp.reLaunch(ENTRY);
    await page.waitFor(400);
    let data = await page.data();
    if (data.decision.outcome !== 'auth_redirect') throw new Error('step1 expected auth_redirect, got ' + data.decision.outcome);
    await shot(page, '01_restricted_entry.png', 'Guest reaches restricted entry; boundary decision=auth_redirect/401');

    // Step 2: tap "Follow boundary redirect" -> real wx.redirectTo -> auth page.
    const follow = await page.$('.btn');
    if (!follow) throw new Error('redirect button not found');
    await follow.tap();
    await new Promise(r => setTimeout(r, 5000));
    page = await mp.currentPage();
    if (page.path !== 'pages/auth/index') throw new Error('step2 not on auth page: ' + page.path);
    await shot(page, '02_auth_page.png', 'Real wx.redirectTo landed on pages/auth/index; redirect query carries original entry');

    // Step 3: tap "Complete authentication" -> authReturn -> reLaunch original page.
    const authBtn = await page.$('.btn');
    if (!authBtn) throw new Error('auth button not found');
    await authBtn.tap();
    await new Promise(r => setTimeout(r, 1500));
    page = await mp.currentPage();
    if (page.path !== 'pages/event/member-detail') throw new Error('step3 not back on original page: ' + page.path);
    data = await page.data();
    const eq = page.query || {};
    if (eq.entry_id !== ORIGINAL_QUERY.entry_id) throw new Error('step3 query not preserved: ' + JSON.stringify(eq));
    if (eq.identity !== 'verified') throw new Error('step3 identity not verified: ' + eq.identity);
    await shot(page, '03_return_to_original.png', 'After authentication, returned to original page with query preserved');

    manifest.ok = true;
    manifest.return_path = page.path;
    manifest.return_query = eq;
  } catch (e) {
    manifest.ok = false;
    manifest.error = String(e && e.stack || e);
  }
  fs.writeFileSync(path.join(SHOTS, 'manifest.json'), JSON.stringify(manifest, null, 2), 'utf-8');
  process.stdout.write(JSON.stringify(manifest) + '\n');
  process.exit(manifest.ok ? 0 : 1);
})().catch((e) => {
  process.stdout.write(JSON.stringify({ ok: false, error: String(e && e.stack || e) }) + '\n');
  process.exit(1);
});
