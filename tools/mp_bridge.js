/*
 * Real-device bridge stub for miniprogram-automator (Node SDK).
 *
 * Swap point: on a machine with WeChat DevTools (CLI/HTTP service port enabled),
 * replace the local stub page stack in tests/test_auth_return.py with a call to
 * this bridge. pytest passes one matrix row as JSON on argv; the bridge returns
 * one JSON line on stdout with the observed page path / query / api status.
 *
 * Setup: npm i miniprogram-automator
 *        enable DevTools: Settings -> Security -> CLI/HTTP service port
 *
 * This file is a documented integration stub; the runnable evidence in this
 * bundle uses the Python FastAPI + Playwright interface-stub layer instead,
 * which the order explicitly permits.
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
