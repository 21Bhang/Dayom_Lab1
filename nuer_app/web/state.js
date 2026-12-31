export const fresh = (model="v4") => ({model,turns:[],draft:""});
export function title(chat) {
  const label = chat.turns.length ? chat.turns[0].text : chat.draft?.trim() ? "Draft · " + chat.draft.trim() : "";
  const text=label?.trim().replace(/\s+/gu," ") || "New chat";
  const chars = typeof Intl.Segmenter === "function"
    ? Array.from(new Intl.Segmenter("nus").segment(text), part => part.segment)
    : text.match(/(?:\p{Regional_Indicator}{2}|.)(?:\p{M}|\p{Emoji_Modifier}|\u200d.)*/gu);
  return chars.length>64 ? chars.slice(0,63).join("")+"…" : text;
}
const maxPairs = 15; // Reserve the final slot of the API's 31 messages for the new prompt.
function paired(turns) {
  return turns.flatMap(t=>[{role:"user",content:t.text},{role:"assistant",content:t.reply}]);
}
export function history(chat) {
  return paired(chat.turns);
}
export function messages(chat,text) {
  return [...paired(chat.turns.slice(-maxPairs)),{role:"user",content:text}];
}
export const omitted = chat => 2 * Math.max(0, chat.turns.length - maxPairs);
export function turn(chat,text,result) {
  return {text,reply:result.message.content,reason:result.finish_reason,
    tokens:result.usage.completion_tokens,dropped:omitted(chat)+result.usage.omitted_messages};
}
export function append(chat,text,result) {
  if (!result.message.content.trim()) throw Error("Empty reply. Try a different prompt.");
  const reply=result.message.content;
  if (/[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]/u.test(reply) ||
      Array.from(reply.trim().normalize("NFC")).length > 1200)
    throw Error("Reply cannot be used in conversation history. Try again.");
  chat.turns.push(turn(chat,text,result));
  chat.draft="";
}
export function undo(chat) {
  if (chat.turns.length) chat.draft=chat.turns.pop().text;
}
export const recent = (list,chat) => [chat,...list.filter(x=>x!==chat)];
export const visible = list => list.filter(c => c.turns.length || c.draft?.trim());
