import test from "node:test";
import assert from "node:assert/strict";
import * as m from "../nuer_app/web/api.js";
test("Discover models locally",async()=>{ assert.equal(m.catalog(),"/api/v1/models"); });
test("Resolve chat path",async()=>{ assert.equal(m.endpoint(),"/api/v1/chat"); });
