export const fresh = (model="v4") => ({model,turns:[],draft:""});
export function title(chat) {
  const text=chat.turns[0]?.text?.trim().replace(/\s+/gu," ") || "New chat";
  const chars=Array.from(text);
  return chars.length>64 ? chars.slice(0,63).join("")+"…" : text;
}
export function history(chat) {
  return chat.turns.flatMap(t=>[{role:"user",content:t.text},{role:"assistant",content:t.reply}]);
}
export function messages(chat,text) {
  return [...history(chat).slice(-30),{role:"user",content:text}];
}
export const omitted = chat => Math.max(0,chat.turns.length*2-30);
export function turn(chat,text,result) {
  return {text,reply:result.message.content,reason:result.finish_reason,
    tokens:result.usage.completion_tokens,dropped:omitted(chat)+result.usage.omitted_messages};
}
export function append(chat,text,result) {
  if (!result.message.content.trim()) throw Error("Empty reply. Try a different prompt.");
  chat.turns.push(turn(chat,text,result));
  chat.draft="";
}
export function undo(chat) {
  if (chat.turns.length) chat.draft=chat.turns.pop().text;
}
export const recent = (list,chat) => [chat,...list.filter(x=>x!==chat)];
export const visible = list => list.filter(c=>c.turns.length>0);
