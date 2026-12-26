import test from "node:test";
import assert from "node:assert/strict";
import * as m from "../nuer_app/web/export.js";
test("Exclude drafts from exports",async()=>{ assert.ok(!m.json({model:"v4",draft:"secret",turns:[]}).includes("secret")); });
test("Reject HTML format",async()=>{ assert.throws(()=>m.format("html")); });
test("Include model in filename",async()=>{ assert.equal(m.filename("v4","txt"),"nuer-chat-v4.txt"); });
test("Identify human messages",async()=>{ assert.equal(m.speaker("user","v4"),"You"); });
test("Identify model replies",async()=>{ assert.equal(m.speaker("assistant","v5"),"Nuer GPT v5"); });
test("Keep Nuer text readable",async()=>{ assert.match(m.plain({turns:[{text:"ŋ",reply:"ɛ"}]}),/ŋ/); });
