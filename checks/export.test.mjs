import test from "node:test";
import assert from "node:assert/strict";
import * as m from "../nuer_app/web/export.js";
test("Exclude drafts from exports",async()=>{ assert.ok(!m.json({model:"v4",draft:"secret",turns:[]}).includes("secret")); });
test("Reject HTML format",async()=>{ assert.throws(()=>m.format("html")); });
