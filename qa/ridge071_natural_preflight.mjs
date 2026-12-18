import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {readFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {test} from "node:test";

const workflow=readFileSync(new URL("../.github/workflows/shelter044.yml",import.meta.url),"utf8");
const job=workflow.split("\n  ridge-natural-real-clock:\n")[1];
const configured=job.match(/^      SHRON_RELEASE_IDLE_BUDGET: "(\d+)"$/m)[1];
const runner=fileURLToPath(new URL("./mire064_natural.mjs",import.meta.url));
const ridgeEnv={
 DATABASE_URL:"postgresql+asyncpg://postgres:local-test@127.0.0.1:5432/shron_mire063_ridge067",
 APP_ENV:"development",ENABLE_RIDGE067:"true",SHRON_NATURAL_RIDGE:"1",
 MIRE063_MODE:"on",SHRON_MIRE_WIDTH:"390",BOT_TOKEN:"123456:LOCAL_TEST_BOT",
 SHRON_RELEASE_IDLE_BUDGET:configured,
};
const run=overrides=>spawnSync(process.execPath,[runner,"--check-config"],{
 env:{...ridgeEnv,...overrides},encoding:"utf8",
});

test("actual two-chapter CI budget passes runner preflight without starting the game",()=>{
 const r=run();
 assert.equal(r.status,0,r.stderr);
 assert.match(r.stdout,/Mire \+ Ridge, real clock/);
 assert.match(job,/node qa\/mire064_natural\.mjs --check-config/);
 const timeout=Number(job.match(/timeout-minutes: (\d+)/g).at(-1).split(" ").at(-1));
 assert.ok(timeout*60>Number(configured)+300,"Allow command and startup overhead");
});

test("invalid configuration and accelerated clock are rejected",()=>{
 for(const seconds of ["-1","1.1","10801","invalid"]){
  const r=run({SHRON_RELEASE_IDLE_BUDGET:seconds});
  assert.notEqual(r.status,0);
  assert.match(r.stderr,/SHRON_RELEASE_IDLE_BUDGET=/);
 }
 assert.notEqual(run({SHRON_IDLE_CLOCK:"forbidden"}).status,0);
 assert.notEqual(run({DATABASE_URL:"postgresql+asyncpg://example.invalid/shron_mire063_ridge067"}).status,0);
});

test("standalone first chapter keeps the previous safety cap",()=>{
 const mire={
  SHRON_NATURAL_RIDGE:"0",APP_ENV:"production",ENABLE_MIRE063_LIVE:"true",
  DATABASE_URL:"postgresql+asyncpg://postgres:local-test@127.0.0.1:5432/shron_release064_test",
 };
 assert.equal(run({...mire,SHRON_RELEASE_IDLE_BUDGET:"7200"}).status,0);
 const r=run({...mire,SHRON_RELEASE_IDLE_BUDGET:"7201"});
 assert.notEqual(r.status,0);
 assert.match(r.stderr,/0 to 7200 seconds/);
});
