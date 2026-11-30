/*
 * Legacy single-row automator bridge (Node SDK) - RETAINED FOR REFERENCE.
 *
 * Superseded in this rework by tools/automator_runner.js (24-cell driver) and
 * tools/ac3_capture.js (AC3 walk), which drive the real mini program in
 * miniprogram/ via miniprogram-automator. Those two scripts produced the
 * committed evidence in evidence/automator_24_raw.txt and evidence/mp_shots/.
 *
 * This file remains as a minimal single-row example: it launches WeChat DevTools
 * with automator.launch(), reLaunch()s one page, and prints one JSON line.
 * Setup: npm i miniprogram-automator; DevTools -> Settings -> Security ->
 * enable the CLI/HTTP service port.
 */
const automator = require('miniprogram-automator');
const row = JSON.parse(process.argv[2]);

(async () => {
  const mp = await automator.launch({
    projectPath: row.projectPath,
    port: row.port || 9420,
    account: row.openid, // identity via testAccounts()/account
  });
  const exceptions = [];
  mp.on('exception', (e) => exceptions.push(String(e.message || e)));
  try {
    const query = row.query || {};
    const page = await mp.reLaunch(row.entryPath);
    await page.waitFor(row.readySelector || '.app-root'); // condition, not sleep
    const shot = row.shotPath
      ? await mp.screenshot({ path: row.shotPath })
      : null;
    process.stdout.write(JSON.stringify({
      ok: true,
      path: page.path,
      query: page.query,
      exceptions,
      shotPath: row.shotPath || null,
    }) + '\n');
  } finally {
    await mp.close();
  }
})().catch((e) => {
  process.stdout.write(JSON.stringify({ ok: false, error: String(e) }) + '\n');
  process.exitCode = 1; // fail-closed: pytest asserts ok===true, never skips
});
