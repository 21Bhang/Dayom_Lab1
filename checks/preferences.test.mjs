import test from "node:test";
import assert from "node:assert/strict";
import * as m from "../nuer_app/web/preferences.js";
test("Default to greedy sampling",async()=>{ assert.equal(m.defaults.temperature,0); });
test("Allow exact token cap",async()=>{ assert.equal(m.tokens("96"),96); });
test("Reject fractions",async()=>{ assert.throws(()=>m.tokens("3.5")); });
test("Require positive tokens",async()=>{ assert.throws(()=>m.tokens("0")); });
test("Reject blank fields",async()=>{ assert.throws(()=>m.number(" ")); });
test("Reject high temperature",async()=>{ assert.throws(()=>m.temperature("1.1")); });
