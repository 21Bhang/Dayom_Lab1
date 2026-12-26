export const fresh = (model="v4") => ({model,turns:[],draft:""});
export const title = chat => chat.turns[0]?.text || "New chat";
export function history(chat) {
  return chat.turns.flatMap(t=>[{role:"user",content:t.text},{role:"assistant",content:t.reply}]);
}
