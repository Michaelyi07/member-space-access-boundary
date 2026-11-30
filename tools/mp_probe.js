/* Connectivity probe: connect to an IDE automation endpoint opened by
 * `cli auto` (manually started, E2E harness spawns it), drive the fictional
 * mini program page, and read page.path / query / data. Fails closed.
 */
const automator = require('miniprogram-automator');

(async () => {
  const mp = await automator.connect({ wsEndpoint: process.env.AUTOMATOR_WS || 'ws://127.0.0.1:9420' });
  const page = await mp.reLaunch('/pages/home/index?identity=verified');
  await page.waitFor(800);
  const out = {
    ok: true,
    path: page.path,
    query: page.query,
    identity: (await page.data()).identity,
  };
  process.stdout.write(JSON.stringify(out) + '\n');
  // do NOT mp.close(): we connect to a shared IDE instance; disconnect only.
})().catch((e) => {
  process.stdout.write(JSON.stringify({ ok: false, error: String(e && e.stack || e) }) + '\n');
  process.exitCode = 1;
});
