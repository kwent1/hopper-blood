// Actual served JS/WASM bridge through a loopback listener in Node's WASM engine.
// The unchanged worker's method signatures are exercised without external fetch.
import fs from "node:fs";
import assert from "node:assert/strict";
import crypto from "node:crypto";
const [base,jarPath] = process.argv.slice(2);
const origin=new URL(base).origin;
assert.equal(new URL(base).hostname,"127.0.0.1");
globalThis.location={href:origin+"/web/check-worker.js",origin};
const js=await (await fetch(origin+"/web/hopper_web.js")).text();
const m=await import("data:text/javascript;base64,"+Buffer.from(js).toString("base64"));
await m.default({module_or_path:"/web/hopper_web_bg.wasm"});
const library=await (await fetch(origin+"/api/library/full")).text();
const checker=new m.Checker(library);
assert.equal(checker.entries(),5680);
assert.equal(m.slug("https://modrinth.com/mod/small"),"small");
assert.equal(m.project_url("small"),"https://api.modrinth.com/v2/project/small");
const jar=new Uint8Array(fs.readFileSync(jarPath));
const project=JSON.stringify({project_type:"mod",slug:"small",title:"Small",icon_url:"https://cdn.modrinth.com/icon.png",license:{id:"MIT"},source_url:"https://github.com/a/b",loaders:["fabric"],game_versions:["26.3"]});
const versions=JSON.stringify([{id:"smallv1",version_number:"1.0",loaders:["fabric"],game_versions:["26.3"],files:[{primary:true,filename:"small.jar",url:"https://cdn.modrinth.com/data/small.jar",size:jar.length,hashes:{sha512:crypto.createHash("sha512").update(jar).digest("hex")}}]}]);
assert(JSON.parse(checker.start(project,"small",undefined,false)).versions_url.startsWith("https://api.modrinth.com/v2/project/small/version"));
assert.equal(JSON.parse(checker.pick(project,"small",versions,undefined)).file_name,"small.jar");
const checked=JSON.parse(checker.check(project,"small",versions,undefined,jar,false));
assert.equal(checked.report.verdict,"fully_portable");
assert.throws(()=>checker.port(),/does not generate/);
console.log("PASS actual HTTP-served WASM, 5,680 library entries and unchanged worker call shape; browser port explicitly unavailable");
