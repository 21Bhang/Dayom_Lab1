import test from "node:test";
import assert from "node:assert/strict";
import * as m from "../nuer_app/web/api.js";
test("Discover models locally",async()=>{ assert.equal(m.catalog(),"/api/v1/models"); });
test("Resolve chat path",async()=>{ assert.equal(m.endpoint(),"/api/v1/chat"); });
test("Serialize Nuer messages",async()=>{ assert.equal(JSON.parse(m.body("v5",["ŋ"],{})).messages[0],"ŋ"); });
test("Limit serialized settings",async()=>{ assert.ok(!m.body("v4",[],{private:"secret"}).includes("secret")); });
test("Forward abort signal",async()=>{ const signal=new AbortController().signal;assert.equal(m.options("",signal).signal,signal); });
test("Post JSON bodies",async()=>{ assert.equal(m.options("").headers["Content-Type"],"application/json"); });
