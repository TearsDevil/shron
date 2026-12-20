export const worldParts=["dawn","day","dusk","night"] as const;
export const worldWeather=["clear","rain","fog","wind","storm"] as const;
export type Conditions130={part:typeof worldParts[number];weather:typeof worldWeather[number];refreshIn:number;slot:number};
export function readConditions130(value:unknown):Conditions130|undefined{
 if(!value||typeof value!=="object")return;
 const w=value as Partial<Conditions130>;
 if(!worldParts.includes(w.part as Conditions130["part"])||!worldWeather.includes(w.weather as Conditions130["weather"])||
    typeof w.refreshIn!=="number"||!Number.isFinite(w.refreshIn)||w.refreshIn<0||typeof w.slot!=="number"||!Number.isSafeInteger(w.slot)||w.slot<0)return;
 return {part:w.part!,weather:w.weather!,refreshIn:w.refreshIn,slot:w.slot};
}
export function delayConditions130(refreshIn:number){
 return Math.max(1000,Math.min(3_600_000,Math.ceil(refreshIn*1000)+250));
}
export function canShowWeather130<T extends {part:Conditions130["part"];weather:Conditions130["weather"];slot:number}>(offer:T|undefined,current:Conditions130|undefined){
 return !!offer&&!!current&&offer.part===current.part&&offer.weather===current.weather&&offer.slot===current.slot;
}
export const partLabel130={dawn:"Утро",day:"День",dusk:"Вечер",night:"Ночь"} as const;
export const weatherLabel130={clear:"Ясно",rain:"Дождь",fog:"Туман",wind:"Ветер",storm:"Гроза"} as const;

const residents={
 elder:{
  rain:"Пока с крыши каплет наружу, это ещё хорошая крыша.",
  fog:"В тумане спорить проще. Сразу не видно, с кем потом мириться.",
  wind:"Пусть ветер воет. За свои дрова он всё равно не заплатит.",
  storm:"Гром громом, а засов сам себя не задвинет.",
  dawn:"Ночь пережили. Не будем портить начало дня дурным продолжением.",
  day:"При свете дня всё видно. Особенно сколько мы вчера не доделали.",
  dusk:"Свет уходит. Делам бы с него пример брать.",
  night:"За дверью ночь. Пусть сегодня там и ночует.",
 },
 savvana:{
  rain:"Мокрые рукава сними. Сушить их на себе — занятие для покойников.",
  fog:"В тумане держись тропы. Она одна не притворяется лекарем.",
  wind:"Затяни платок. От продутого уха у меня отвар, а от упрямства ничего.",
  storm:"Пока гремит, сядь подальше от двери. Сквозняк я еще выгоню, гром — нет.",
  dawn:"Утром руки слушаются лучше. Самое время сменить повязку.",
  day:"Хорошо видно, где чистая ткань. Ночью вы все в этом на удивление уверены.",
  dusk:"Ещё видно травы. Собирай сейчас, пока вся трава не стала одной и той же.",
  night:"Отдыхай. Ночью раны любят тишину, а люди почему-то наоборот.",
 },
 velta:{
  rain:"Сапоги уже хлюпают? Значит, из похода хоть кто-то вернулся с голосом.",
  fog:"В тумане всякий куст похож на знакомого. Иные знакомые ему за это ещё спасибо скажут.",
  wind:"Ветер дверь дёргает. Если это гость, пусть хоть дрова принесёт.",
  storm:"Как гром стихнет, скажи ему, что очередь жаловаться была моя.",
  dawn:"Кто встал раньше солнца, тот знает: солнце живёт куда разумнее.",
  day:"Развиднелось. Теперь видно, кто вчера обещал подмести.",
  dusk:"Вот и вечер. Наконец можно сказать, что со вчерашними делами не успели.",
  night:"Не всматривайся в окно. Ещё кто-нибудь решит, что его ждут.",
 },
} as const;
type Resident=keyof typeof residents;
export function residentWeather130(id:Resident,c:Pick<Conditions130,"part"|"weather">){
 return residents[id][c.weather==="clear"?c.part:c.weather];
}
