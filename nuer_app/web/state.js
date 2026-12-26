export const fresh = (model="v4") => ({model,turns:[],draft:""});
export const title = chat => chat.turns[0]?.text || "New chat";
