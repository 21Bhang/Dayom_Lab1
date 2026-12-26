import test from "node:test";
import assert from "node:assert/strict";
import * as m from "../nuer_app/web/render.js";
test("Identify v4 replies",async()=>{ assert.equal(m.label("v4"),"Nuer GPT v4"); });
test("Identify v5 replies",async()=>{ assert.equal(m.label("v5"),"Nuer GPT v5"); });
test("Annotate capped replies",async()=>{ assert.match(m.size({tokens:3,reason:"length"}),/limit/); });
test("Hide limit for EOS",async()=>{ assert.doesNotMatch(m.size({reason:"stop"}),/limit/); });
test("Mention omitted turns",async()=>{ assert.match(m.details({tokens:1,dropped:4}),/4 older/); });
test("Hide omissions for short history",async()=>{ assert.doesNotMatch(m.details({tokens:2,dropped:0}),/older/); });
