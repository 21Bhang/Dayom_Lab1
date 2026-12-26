import test from "node:test";
import assert from "node:assert/strict";
import * as m from "../nuer_app/web/state.js";
test("Start with baseline model",async()=>{ assert.equal(m.fresh().model,"v4"); });
test("Preserve explicit selection",async()=>{ assert.equal(m.fresh("v5").model,"v5"); });
