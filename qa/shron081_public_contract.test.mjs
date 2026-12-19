import {execFileSync} from "node:child_process";
import assert from "node:assert/strict";
import {existsSync} from "node:fs";
import test from "node:test";

const root = new URL("../", import.meta.url);

test("versioned public checkout does not contain private image bundles", () => {
  const paths = execFileSync("git", ["ls-files", "-z"], {cwd: root, encoding:"utf8"}).split("\0");
  assert.ok(paths.some(p => p === "qa/shron081_public_smoke.mjs"));
  assert.deepEqual(paths.filter(p => p.split("/").some(part => part.toLowerCase().endsWith("-private"))), []);
  for (const prefix of ["world078", "ridge078", "inventory080", "travel081", "events081"]) {
    assert.equal(existsSync(new URL("frontend/public/assets/"+prefix+"-private", root)), false);
  }
});
