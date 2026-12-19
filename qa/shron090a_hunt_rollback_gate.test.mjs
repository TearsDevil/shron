import { test, after } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { PGlite } from '@electric-sql/pglite';

// Dedicated in-memory PostgreSQL WASM: never connects to any database service.
const db = new PGlite();
const sql = readFileSync(new URL('./shron090a_hunt_rollback_gate.sql', import.meta.url), 'utf8');
await db.exec('CREATE TABLE public.characters (narrative jsonb, status text)');
after(() => db.close());
const pack = (hunt, extra = {}) => ({_hunt087: hunt, ...extra});
const terminal = (status, battle) => ({revision: 6, status, receipt: {loot: []},
  ...(battle ? {battle: {status: battle}} : {})});

async function gate(cases) {
  await db.exec('TRUNCATE public.characters');
  for (const [narrative, status = 'IDLE'] of cases)
    await db.query('INSERT INTO public.characters VALUES ($1::jsonb,$2)', [JSON.stringify(narrative), status]);
  const summaries = (await db.exec(sql)).flatMap(step => step.rows).filter(row => Object.hasOwn(row, 'hunt_clear_for_rollback'));
  assert.equal(summaries.length, 1);
  return summaries[0];
}

test('no hunt, idle or complete known receipts permit switching binaries', async () => {
  const clean = await gate([[{}], [pack({revision: 1,status:'idle'})], [pack(terminal('victory','victory'))],
    [pack(terminal('defeat','defeat'))], [pack(terminal('retreated','retreated'))],
    [pack(terminal('retreated'))], [pack(terminal('found'))], [pack(terminal('lost'))]]);
  assert.equal(clean.hunt_clear_for_rollback,true);
  assert.equal(Number(clean.idle),1);
  assert.equal(Number(clean.terminal),6);
});

test('both tracks and active independently block', async () => {
  for (const status of ['tracks','active']) {
    const blocked = await gate([[pack({status,revision:1}),'EXPEDITION']]);
    assert.equal(blocked.hunt_clear_for_rollback,false);
    assert.equal(Number(blocked[status]),1);
  }
});

test('unknown/null, malformed revision, impossible terminal or residual data block', async () => {
  for (const payload of [null, [], {status:'idle'}, {status:'idle',revision:'2'},
    {status:'idle',revision:2,battle:{}},{status:'idle',revision:2,receipt:{}},
    {status:'in_future',revision:2},{status:'victory',revision:3},
    terminal('victory'),terminal('defeat','active'),terminal('found','found')]) {
    const blocked = await gate([[pack(payload)]]);
    assert.equal(blocked.hunt_clear_for_rollback,false,JSON.stringify(payload));
    assert.equal(Number(blocked.unknown),1);
  }
});

test('receipt with unexplained expedition lock blocks; independent old routes do not', async () => {
  const payload = terminal('victory','victory');
  assert.equal((await gate([[pack(payload),'EXPEDITION']])).hunt_clear_for_rollback,false);
  for (const extra of [{edge:{area:'overgrown_edge'}},{mire_boss063:{atHut:false}},{dry_ridge067:{away:true}}])
    assert.equal((await gate([[pack(payload, extra),'EXPEDITION']])).hunt_clear_for_rollback,true);
});

test('SQL returns no individual rows or fields', async () => {
  const blocked = await gate([[pack({status:'tracks',revision:1,private:'classified'}),'EXPEDITION']]);
  assert.deepEqual(Object.keys(blocked).sort(), ['active','hunt_clear_for_rollback','idle','terminal','tracks','unknown']);
});
