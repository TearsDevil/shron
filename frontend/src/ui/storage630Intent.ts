// Ephemeral UI selection only. Neither position nor ownership may come from
// this value; native movement response and storage gate remain authoritative.
let pending:{player:string;slot:number}|undefined;
export function setStorage630Intent(player:string,slot:number){pending={player,slot};}
export function consumeStorage630Intent(player:string){const p=pending;pending=undefined;return p?.player===player?p.slot:undefined;}
