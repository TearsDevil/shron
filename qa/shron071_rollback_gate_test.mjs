import assert from "node:assert/strict";
import {test,after} from "node:test";
import {readFileSync} from "node:fs";
import {PGlite} from "@electric-sql/pglite";
const db=new PGlite();
after(()=>db.close());
await db.exec("CREATE TABLE public.characters (narrative jsonb);");
const q=readFileSync(new URL("./shron071_rollback_gate.sql",import.meta.url),"utf8");
const common={v:1,away:false,rewardGranted:false,firstDecision:"secret",battle:null};
const granted={...common,step:"complete",bossDefeated:true,choice:"silent",rewardGranted:true};
const cases=[
 ["empty/old saves", [null,{"mire_boss063":{status:"complete"}}], {}, true],
 ["valid complete", [{dry_ridge067:granted}], {complete:1}, true],
 ["ongoing combat", [{dry_ridge067:{...common,step:"battle",away:true,battle:{status:"active"}}}], {away_or_active:1},false],
 ["paused at home", [{dry_ridge067:{...common,step:"paused"}}], {unfinished_at_home:1},false],
 ["report pending", [{dry_ridge067:{...common,step:"report",bossDefeated:true,choice:"witness"}}], {unreported:1},false],
 ["unknown, malformed, contradictory", [{dry_ridge067:null},{dry_ridge067:{...granted,bossDefeated:false}},{dry_ridge067:{...granted,v:2}}], {unknown:3},false],
 ["complete but still marked away", [{dry_ridge067:{...granted,away:true}}], {away_or_active:1},false],
 ["combat payload in parked save", [{dry_ridge067:{...common,step:"paused",battle:{status:"active"}}}], {away_or_active:1},false],
];
for(const [name,rows,counts,permitted] of cases)test(name,async()=>{
 await db.exec("TRUNCATE public.characters;");
 for(const row of rows)await db.query("INSERT INTO public.characters VALUES ($1::jsonb)",[row===null?null:JSON.stringify(row)]);
 const data=(await db.exec(q)).find(r=>r.rows.length).rows[0];
 for(const col of ["unknown","away_or_active","unreported","unfinished_at_home","complete"])assert.equal(Number(data[col]),counts[col]??0,col);
 assert.equal(data.ridge_clear_for_066_if_other_checks_pass,permitted);
});
