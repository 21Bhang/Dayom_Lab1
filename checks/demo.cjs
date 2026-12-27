// Run from the project root with Node 20+ and Python 3.
const {execFileSync} = require("node:child_process");
const assert = require("node:assert/strict");
const encode = require("../demo/bpe.js")(require("../data/nus/tokenizer.json").merges);
const inputs = ["", "Malɛ! Ji̱n puɔl?", "Ɣän ŋɛ ɔ", "a\u0308", " \n a  b", "𐐷", "\ufeffa", "\x1c", "i̱".repeat(100)];
const python = `
import json, sys
from nuer_bpe import Tokenizer
tok = Tokenizer.load("data/nus/tokenizer.json")
print(json.dumps([tok.encode(x) for x in json.load(sys.stdin)]))
`;
const expected = JSON.parse(execFileSync(process.env.PYTHON || "python", ["-X","utf8","-c", python], {input:JSON.stringify(inputs)}));
inputs.forEach((text,i)=>{
  const tokens = encode(text);
  assert.deepEqual(tokens.map(t=>t.id), expected[i]);
  assert.equal(Buffer.from(tokens.flatMap(t=>t.bytes)).toString(), text);
});
console.log("All tokenizer parity and round-trip cases passed.");
