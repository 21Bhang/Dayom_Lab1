import test from "node:test";
import assert from "node:assert/strict";
import * as m from "../nuer_app/web/state.js";
test("Start with baseline model",async()=>{ assert.equal(m.fresh().model,"v4"); });
test("Preserve explicit selection",async()=>{ assert.equal(m.fresh("v5").model,"v5"); });
test("Isolate turn arrays",async()=>{ assert.notEqual(m.fresh().turns,m.fresh().turns); });
test("Name an empty chat",async()=>{ assert.equal(m.title(m.fresh()),"New chat"); });
test("Pair role messages",async()=>{ assert.deepEqual(m.history({turns:[{text:"x",reply:"y"}]}).map(x=>x.role),["user","assistant"]); });
test("Cap browser history",async()=>{ assert.equal(m.messages({turns:Array(22).fill({})},"x").length,31); });
