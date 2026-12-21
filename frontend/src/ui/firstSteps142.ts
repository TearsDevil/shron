/** Only guidance: no server commands, character flags, or progression here. */
export const compactDialogue142:Record<string,string>={
 prologue_wake:"Очнулся? Хорошо. Я уж думал, придётся греть избу на одного.",
 node_stove_briefing:"Лучина в сундуке, дрова у стены. Собери их и разожги печь.",
 node_key_riddle:"Ключ от клети ищи у телеги старосты. Если там нечисть, проверь межевой камень.",
 node_first_expedition_briefing:"Проверь засов и забери хворост у порога. Скоро стемнеет.",
};

export function readGuide142(hero:string):boolean{
 try{return localStorage.getItem("shron:guide142:"+hero)==="off"}catch{return false}
}
export function writeGuide142(hero:string,off:boolean){
 try{localStorage.setItem("shron:guide142:"+hero,off?"off":"on")}catch{/* Storage is optional. */}
}
