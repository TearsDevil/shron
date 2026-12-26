/** Only guidance: no server commands, character flags, or progression here. */
export function readGuide142(hero:string):boolean{
 try{return localStorage.getItem("shron:guide142:"+hero)==="off"}catch{return false}
}
export function writeGuide142(hero:string,off:boolean){
 try{localStorage.setItem("shron:guide142:"+hero,off?"off":"on")}catch{/* Storage is optional. */}
}
