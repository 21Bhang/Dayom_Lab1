import test from "node:test";
import assert from "node:assert/strict";
import * as m from "../nuer_app/web/composer.js";
test("Expose Nuer open vowels",async()=>{ assert.ok(m.letters.includes("ɛ") && m.letters.includes("ɔ")); });
test("Map dotted circle to combining mark",async()=>{ assert.equal(m.glyph("◌̱"),"̱"); });
test("Preserve velar nasal",async()=>{ assert.equal(m.glyph("ŋ"),"ŋ"); });
test("Treat Unicode codepoints as characters",async()=>{ assert.ok(m.fits("😊".repeat(1200))); });
test("Reject overlong messages",async()=>{ assert.ok(!m.fits("a".repeat(1201))); });
test("Compose vowel marks",async()=>{ assert.equal(m.clean(" ä "),"ä"); });
