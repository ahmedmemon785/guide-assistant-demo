// Checks that the browser engine gives the same kind and first source as the Python one.
const fs = require("fs");
require("./docs/engine.js");
const { build, ask } = globalThis.GuideAssistant;
const ix = build(JSON.parse(fs.readFileSync("docs/index.json", "utf8")));
const expected = JSON.parse(fs.readFileSync("parity_expected.json", "utf8"));
let bad = 0;
for (const e of expected) {
  const a = ask(ix, e.q);
  const ok = a.kind === e.kind && (a.sources[0] || null) === e.first;
  if (!ok) { bad++; console.log("MISMATCH", e.q, a.kind, a.sources[0], "vs", e.kind, e.first); }
}
console.log(`parity: ${expected.length - bad}/${expected.length} identical`);
process.exit(bad ? 1 : 0);
