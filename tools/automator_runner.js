/* miniprogram-automator driver for the 24-cell access-boundary matrix.
 * Connects to a live IDE automation endpoint on loopback port 9420 opened by
 * `cli auto` on the fictional mini-program project.
 *
 * stdin: one JSON line per row: {entry, identity, expect_path, ...}
 * stdout: one JSON line per row: {ok, entry, identity, observed:{...}, error?}
 * Fails closed: any driver exception is reported ok:false, never skipped.
 */
const automator = require('miniprogram-automator');

const ENTRY_PAGE = {
  home: 'pages/home/index', event_list: 'pages/event/list',
  public_event_detail: 'pages/event/detail', member_event_detail: 'pages/event/member-detail',
  demand_square: 'pages/demand/square', demand_detail: 'pages/demand/detail',
  member_directory: 'pages/member/directory', concierge_chat: 'pages/concierge/chat',
};

function readRows() {
  const fs = require('fs');
  const raw = fs.readFileSync(0, 'utf-8').trim();
  if (!raw) return [];
  return raw.split('\n').filter(Boolean).map((l) => JSON.parse(l));
}

(async () => {
  const rows = readRows();
  const wsEndpoint = process.env.AUTOMATOR_WS || 'ws://127.0.0.1:9420';
  const mp = await automator.connect({ wsEndpoint });
  for (const row of rows) {
    const out = { ok: false, entry: row.entry, identity: row.identity };
    try {
      const target = ENTRY_PAGE[row.entry];
      if (!target) throw new Error('unknown entry ' + row.entry);
      // launch the entry page directly as the given identity. The page's
      // onLoad runs the engine's decide() and redirects if restricted.
      const page = await mp.reLaunch('/' + target + '?identity=' + row.identity);
      await page.waitFor(250);
      // After an onLoad redirectTo, currentPage() is the actual landed page.
      const landed = await mp.currentPage();
      const data = await landed.data();
      const decision = data.decision || {};
      out.observed = {
        landed_path: landed.path,          // page the emulator is showing
        path: decision.path,               // target path decided by the engine
        outcome: decision.outcome,
        api_status: decision.api_status,
        contact_visible: decision.contact_visible,
      };
      out.ok = true;
    } catch (e) {
      out.error = String(e && e.message || e);
    }
    process.stdout.write(JSON.stringify(out) + '\n');
  }
  process.exit(0);
})().catch((e) => {
  process.stdout.write(JSON.stringify({ ok: false, fatal: String(e && e.stack || e) }) + '\n');
  process.exit(1);
});
