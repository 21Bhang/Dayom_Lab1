import test from "node:test";
import assert from "node:assert/strict";
import * as apiTests from "../nuer_app/web/api.js";
import * as composerTests from "../nuer_app/web/composer.js";
import * as exportTests from "../nuer_app/web/export.js";
import * as preferencesTests from "../nuer_app/web/preferences.js";
import * as renderTests from "../nuer_app/web/render.js";
import * as stateTests from "../nuer_app/web/state.js";

// api
test("Discover models locally",async()=>{ assert.equal(apiTests.catalog(),"/api/v1/models"); });
test("Resolve chat path",async()=>{ assert.equal(apiTests.endpoint(),"/api/v1/chat"); });
test("Serialize Nuer messages",async()=>{ assert.equal(JSON.parse(apiTests.body("v5",["ŋ"],{})).messages[0],"ŋ"); });
test("Limit serialized settings",async()=>{ assert.ok(!apiTests.body("v4",[],{private:"secret"}).includes("secret")); });
test("Forward abort signal",async()=>{ const signal=new AbortController().signal;assert.equal(apiTests.options("",signal).signal,signal); });
test("Post JSON bodies",async()=>{ assert.equal(apiTests.options("").headers["Content-Type"],"application/json"); });
test("Read success responses",async()=>{ assert.equal(await apiTests.read({ok:true,json:()=>42}),42); });
test("Propagate server errors",async()=>{ await assert.rejects(apiTests.read({ok:false,json:()=>({error:"retry"})}),/retry/); });
test("Reject an empty catalog",async()=>{ assert.throws(()=>apiTests.available({models:[]})); });
test("Reject the wrong model",async()=>{ assert.throws(()=>apiTests.validate({model:"v5",message:{content:"x"},usage:{}},"v4")); });

// composer
test("Expose Nuer open vowels",async()=>{ assert.ok(composerTests.letters.includes("ɛ") && composerTests.letters.includes("ɔ")); });
test("Map dotted circle to combining mark",async()=>{ assert.equal(composerTests.glyph("◌̱"),"̱"); });
test("Preserve velar nasal",async()=>{ assert.equal(composerTests.glyph("ŋ"),"ŋ"); });
test("Treat Unicode codepoints as characters",async()=>{ assert.ok(composerTests.fits("😊".repeat(1200))); });
test("Reject overlong messages",async()=>{ assert.ok(!composerTests.fits("a".repeat(1201))); });
test("Compose vowel marks",async()=>{ assert.equal(composerTests.clean(" ä "),"ä"); });
test("Keep underlined i",async()=>{ assert.equal(composerTests.clean("i̱"),"i̱"); });
test("Submit Enter",async()=>{ assert.ok(composerTests.submits({key:"Enter"})); });
test("Allow Shift Enter newlines",async()=>{ assert.ok(!composerTests.submits({key:"Enter",shiftKey:true})); });
test("Protect composition key events",async()=>{ assert.ok(!composerTests.submits({key:"Enter",isComposing:true})); });

// export
test("Exclude drafts from exports",async()=>{ assert.ok(!exportTests.json({model:"v4",draft:"secret",turns:[]}).includes("secret")); });
test("Reject HTML format",async()=>{ assert.throws(()=>exportTests.format("html")); });
test("Include model in filename",async()=>{ assert.equal(exportTests.filename("v4","txt"),"nuer-chat-v4.txt"); });
test("Identify human messages",async()=>{ assert.equal(exportTests.speaker("user","v4"),"You"); });
test("Identify model replies",async()=>{ assert.equal(exportTests.speaker("assistant","v5"),"Nuer GPT v5"); });
test("Keep Nuer text readable",async()=>{ assert.match(exportTests.plain({turns:[{text:"ŋ",reply:"ɛ"}]}),/ŋ/); });
test("Keep JSON role order",async()=>{ assert.equal(JSON.parse(exportTests.json({turns:[{text:"a",reply:"b"}]})).messages[1].role,"assistant"); });
test("Reject empty downloads",async()=>{ assert.throws(()=>exportTests.serialize({turns:[]},"txt")); });
test("Use UTF-8 for plain text",async()=>{ assert.match(exportTests.mime("txt"),/utf-8/); });
test("Use JSON content type",async()=>{ assert.match(exportTests.mime("json"),/application\/json/); });

// preferences
test("Default to greedy sampling",async()=>{ assert.equal(preferencesTests.defaults.temperature,0); });
test("Allow exact token cap",async()=>{ assert.equal(preferencesTests.tokens("96"),96); });
test("Reject fractions",async()=>{ assert.throws(()=>preferencesTests.tokens("3.5")); });
test("Require positive tokens",async()=>{ assert.throws(()=>preferencesTests.tokens("0")); });
test("Reject blank fields",async()=>{ assert.throws(()=>preferencesTests.number(" ")); });
test("Reject high temperature",async()=>{ assert.throws(()=>preferencesTests.temperature("1.1")); });
test("Accept bounded variation",async()=>{ assert.equal(preferencesTests.temperature("0.5"),.5); });
test("Round trip preferences",async()=>{ const t={},l={};preferencesTests.write(t,l,preferencesTests.defaults);assert.deepEqual(preferencesTests.read(t,l),preferencesTests.defaults); });
test("Reject foreign checkpoints",async()=>{ assert.equal(preferencesTests.valid("other"),false); });
test("Label model choices",async()=>{ assert.equal(preferencesTests.caption("v5"),"Nuer GPT v5"); });

// render
test("Identify v4 replies",async()=>{ assert.equal(renderTests.label("v4"),"Nuer GPT v4"); });
test("Identify v5 replies",async()=>{ assert.equal(renderTests.label("v5"),"Nuer GPT v5"); });
test("Annotate capped replies",async()=>{ assert.match(renderTests.size({tokens:3,reason:"length"}),/limit/); });
test("Hide limit for EOS",async()=>{ assert.doesNotMatch(renderTests.size({reason:"stop"}),/limit/); });
test("Mention omitted turns",async()=>{ assert.match(renderTests.details({tokens:1,dropped:4}),/4 older/); });
test("Hide omissions for short history",async()=>{ assert.doesNotMatch(renderTests.details({tokens:2,dropped:0}),/older/); });
test("Keep markup inert",async()=>{ globalThis.document={createElement:()=>({})};assert.equal(renderTests.node("div","<b>").textContent,"<b>"); });
test("Use non-submit controls",async()=>{ globalThis.document={createElement:()=>({})};assert.equal(renderTests.button("copy",()=>{}).type,"button"); });
test("Preserve line breaks",async()=>{ globalThis.document={createElement:()=>({})};assert.equal(renderTests.node("div","a\nb").textContent,"a\nb"); });
test("Label selected navigation",async()=>{ globalThis.document={createElement:()=>({setAttribute(k,v){this[k]=v}})};assert.equal(renderTests.link("a",true,()=>{})["aria-current"],"true"); });

// state
test("Start with baseline model",async()=>{ assert.equal(stateTests.fresh().model,"v4"); });
test("Preserve explicit selection",async()=>{ assert.equal(stateTests.fresh("v5").model,"v5"); });
test("Isolate turn arrays",async()=>{ assert.notEqual(stateTests.fresh().turns,stateTests.fresh().turns); });
test("Name an empty chat",async()=>{ assert.equal(stateTests.title(stateTests.fresh()),"New chat"); });
test("Pair role messages",async()=>{ assert.deepEqual(stateTests.history({turns:[{text:"x",reply:"y"}]}).map(x=>x.role),["user","assistant"]); });
test("Cap browser history",async()=>{ assert.equal(stateTests.messages({turns:Array(22).fill({})},"x").length,31); });
test("Count dropped pairs",async()=>{ assert.equal(stateTests.omitted({turns:Array(18)}),6); });
test("Block empty replies",async()=>{ assert.throws(()=>stateTests.append(stateTests.fresh(),"x",{message:{content:" "}}),/Empty/); });
test("Restore editable prompt",async()=>{ const c={turns:[{text:"x"}]};stateTests.undo(c);assert.equal(c.draft,"x"); });
test("Deduplicate recent chats",async()=>{ const c=stateTests.fresh();assert.equal(stateTests.recent([c],c).length,1); });

test("Submit only plain Enter and leave composition and newlines alone", () => {
  const events = [];
  const form = {requestSubmit: () => events.push("submit")};
  const key = {key: "Enter", preventDefault: () => events.push("prevent")};
  composerTests.keyboard({...key, shiftKey: true}, form);
  composerTests.keyboard({...key, isComposing: true}, form);
  composerTests.keyboard({...key, key: "ŋ"}, form);
  assert.deepEqual(events, []);
  composerTests.keyboard(key, form);
  assert.deepEqual(events, ["prevent", "submit"]);
});

test("Only append responses with usable assistant metadata", () => {
  const valid = {
    model: "v4", message: {role: "assistant", content: "Ɣän"},
    finish_reason: "stop", usage: {completion_tokens: 2, omitted_messages: 0}
  };
  assert.equal(apiTests.validate(valid, "v4"), valid);
  for (const invalid of [
    null, {...valid, model: "v5"}, {...valid, message: {role: "user", content: "ŋ"}},
    {...valid, finish_reason: "unknown"}, {...valid, usage: {}},
    {...valid, usage: {completion_tokens: -1, omitted_messages: 0}},
    {...valid, usage: {completion_tokens: 1, omitted_messages: "2"}}
  ]) assert.throws(() => apiTests.validate(invalid, "v4"), /Unexpected model response/);
});

test("Give each copy control a turn number and keep the visible label", () => {
  const previous = globalThis.document;
  try {
    globalThis.document = {createElement: () => ({
      children: [],
      append(...nodes) { this.children.push(...nodes); },
      setAttribute(key, value) { this[key] = value; }
    })};
    const turn = {text: "Malɛ!", reply: "ŋ", tokens: 1};
    const cards = renderTests.cards({model: "v4", turns: [turn, turn]});
    for (const i of [0, 1]) {
      const copy = cards[2*i + 1].children.find(b => b.textContent === "Copy");
      assert.equal(copy["aria-label"], "Copy Nuer GPT v4 reply " + (i+1));
    }
  } finally {
    globalThis.document = previous;
  }
});

test("Keep combining underlines attached at the sidebar title limit", () => {
  const prefix = "a".repeat(62) + "i̱";
  const chat = {turns: [{text: prefix + "ŋɛ"}]};
  assert.equal(stateTests.title(chat), prefix + "…");
  assert.equal(chat.turns[0].text, prefix + "ŋɛ");
  assert.equal(stateTests.title({turns: [{text: prefix + "ŋ"}]}), prefix + "ŋ");
});

test("Keep first drafts discoverable without exporting unsent text", () => {
  const chat = stateTests.fresh();
  chat.draft = "  Ji̱n puɔl?  ";
  assert.deepEqual(stateTests.visible([chat, stateTests.fresh()]), [chat]);
  assert.equal(stateTests.title(chat), "Draft · Ji̱n puɔl?");
  assert.deepEqual(exportTests.snapshot(chat).messages, []);
  chat.draft = "  ";
  assert.deepEqual(stateTests.visible([chat]), []);
});

test("Build requests from only the latest 15 pairs but export the entire chat", () => {
  const chat = stateTests.fresh();
  let reads = 0;
  chat.turns.push({get text() { reads++; return "first"; }, reply: "old"});
  for (let i=1; i<=15; i++) chat.turns.push({text: "q"+i, reply: "a"+i});
  const payload = stateTests.messages(chat, "ŋ");
  assert.equal(reads, 0);
  assert.equal(payload.length, 31);
  assert.deepEqual(payload[0], {role: "user", content: "q1"});
  assert.deepEqual(payload.at(-2), {role: "assistant", content: "a15"});
  assert.deepEqual(payload.at(-1), {role: "user", content: "ŋ"});
  assert.equal(stateTests.omitted(chat), 2);
  const transcript = exportTests.snapshot(chat).messages;
  assert.equal(transcript.length, 32);
  assert.equal(transcript[0].content, "first");
});

test("Handle non-JSON and null responses while preserving cancellation", async () => {
  const read = json => apiTests.read({ok:false,status:502,json});
  await assert.rejects(read(()=>JSON.parse("<html>")), /HTTP 502/);
  await assert.rejects(read(()=>null), /Local request failed/);
  const abort = new DOMException("Stopped","AbortError");
  await assert.rejects(read(()=>{throw abort}), e=>e===abort);
});

test("Keep unique supported options in discovery order", () => {
  const original = globalThis.Option;
  try {
    globalThis.Option = class { constructor(label,id){ this.value=id; } };
    const select = {replaceChildren(...items){ this.items=items; }};
    preferencesTests.populate(select,[null,{id:"v5"},{id:"v5"},{id:"other"}]);
    assert.deepEqual(select.items.map(item=>item.value),["v5"]);
    assert.throws(()=>preferencesTests.populate(select,[null,{}]),/supported/);
  } finally { globalThis.Option=original; }
});

test("Insert complete Nuer keypad glyphs within the native limit", () => {
  const field = {value:"ŋɛ",maxLength:3,selectionStart:2,selectionEnd:2,
    focus(){}, setCustomValidity(s){this.error=s;}, reportValidity(){assert.ok(this.error);},
    setRangeText(v,i,j){this.value=this.value.slice(0,i)+v+this.value.slice(j);},
    dispatchEvent(){this.changed=true;}};
  composerTests.insert(field,"i̱");
  assert.equal(field.value,"ŋɛ");
  assert.equal(field.error,"");
  field.selectionStart=1;
  composerTests.insert(field,"i̱");
  assert.equal(field.value,"ŋi̱");
  assert.ok(field.changed);
});

test("Keep unusable replies out of subsequent requests", () => {
  const chat=stateTests.fresh();
  chat.draft="ŋ";
  for (const content of ["a\0b","\ud800","ɛ".repeat(1201)]) {
    assert.throws(()=>stateTests.append(chat,"ŋ",{message:{content}}),/history/);
    assert.equal(chat.draft,"ŋ");
    assert.equal(chat.turns.length,0);
  }
});

test("Changing a displayed token cannot corrupt later encodings", async () => {
  const {default:makeEncoder}=await import("../demo/bpe.js");
  const encode=makeEncoder([[201,155]]);
  const tokens=encode("ɛɛ");
  tokens[0].bytes[0]=0;
  assert.deepEqual(tokens[1].bytes,[201,155]);
  assert.deepEqual(encode("ɛ")[0].bytes,[201,155]);
});

test("Reject inconsistent usage before rendering context warnings", () => {
  const response={model:"v5",message:{role:"assistant",content:"ŋ"},finish_reason:"stop",
    usage:{prompt_tokens:6,completion_tokens:2,total_tokens:8,omitted_messages:2}};
  assert.equal(apiTests.validate(response,"v5"),response);
  for (const change of [{omitted_messages:1},{omitted_messages:32},{total_tokens:7}]) {
    assert.throws(()=>apiTests.validate({...response,usage:{...response.usage,...change}},"v5"));
  }
});

test("Release a transcript URL when the browser rejects download", t => {
  const original=globalThis.document;
  const revoke=t.mock.method(URL,"revokeObjectURL",()=>{});
  try {
    globalThis.document={createElement:()=>({click(){throw Error("blocked");}})};
    assert.throws(()=>exportTests.download({model:"v4",turns:[{text:"ɛ",reply:"ŋ"}]},"txt"),/blocked/);
    assert.equal(revoke.mock.callCount(),1);
    assert.match(revoke.mock.calls[0].arguments[0],/^blob:/);
  } finally { globalThis.document=original; }
});

test("Configure Nuer text entry without English autocorrection", () => {
  const previous=globalThis.document;
  try {
    globalThis.document={createElement:()=>({setAttribute(){}}),querySelectorAll:()=>[]};
    const field={setAttribute(k,v){this[k]=v;}};
    composerTests.bind(field,{}, {replaceChildren(){}});
    assert.equal(field.lang,"nus");
    assert.equal(field.spellcheck,false);
    assert.equal(field.autocorrect,"off");
  } finally { globalThis.document=previous; }
});

test("Fallback title truncation keeps joined characters intact", () => {
  const original=Intl.Segmenter;
  try {
    Intl.Segmenter=undefined;
    for (const unit of ["👩🏾‍💻","🇸🇸","i̱"]) {
      const prefix="ŋ".repeat(62)+unit;
      assert.equal(stateTests.title({turns:[{text:prefix+"abc"}]}),prefix+"…");
    }
  } finally { Intl.Segmenter=original; }
});

test("Report only the newest copy attempt for each status area", async () => {
  const previous=Object.getOwnPropertyDescriptor(globalThis,"navigator");
  let reject;
  const messages=[], status=value=>messages.push(value);
  try {
    Object.defineProperty(globalThis,"navigator",{configurable:true,value:{clipboard:{
      writeText:text=>text==="ŋ" ? Promise.resolve() : new Promise((_,fail)=>{reject=fail;})
    }}});
    const first=renderTests.copy("ɛ",status);
    await renderTests.copy("ŋ",status);
    reject(Error("denied"));
    await first;
    assert.deepEqual(messages,["Copied."]);
    const last=renderTests.copy("ɛ",status);
    reject(Error("denied"));
    await last;
    assert.match(messages[1],/manually/);
  } finally {
    if (previous) Object.defineProperty(globalThis,"navigator",previous);
    else delete globalThis.navigator;
  }
});
