import test from "node:test";
import assert from "node:assert/strict";
import * as m from "../nuer_app/web/composer.js";
test("Expose Nuer open vowels",async()=>{ assert.ok(m.letters.includes("ɛ") && m.letters.includes("ɔ")); });
