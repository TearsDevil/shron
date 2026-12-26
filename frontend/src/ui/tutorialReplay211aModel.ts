/** Ephemeral, illustrative rehearsal of the existing personal prologue.
 * This module has no imports, storage, server/service, character, or reward API.
 * Identifiers intentionally belong to the demonstration, not /v030/command.
 */
export const replayArt211A={
 izba:"/assets/052/day.jpg",night:"/assets/052/night.jpg",cellar:"/assets/0.3.0/rooms/cellar_1/bg_clean.png",
 map:"/assets/world078-private/world_map_base.webp",cart:"/assets/travel081-private/event_broken_cart.webp",
 foe:"/assets/bestiary084-private/encounter_shishiga.webp",elder:"/assets/0.3.0/portraits/portrait_elder_borislav.png",
 stove:"/assets/041/stove.webp",chest:"/assets/071/e2-chest-open.webp",tinder:"/assets/0.3.0/items/luchina.png",
 wood:"/assets/041/raw_firewood.webp",key:"/assets/041/starosta_key.webp",hatch:"/assets/041/hatch.webp",
 bench:"/assets/041/bench.webp",weapon:"/assets/041/knotted_cudgel.webp",door:"/assets/042/door.webp",brush:"/assets/041/dry_branch.webp",
} as const;
export type ReplayAsset211A=keyof typeof replayArt211A;
type Step="wake"|"intro"|"introReply"|"brief"|"stove"|"chest"|"wood"|"fire"|"keyBrief"|"map"|"trailSelect"|"cart"|"fight"|"trail"|"stone"|"home"|"fitKey"|"hatch"|"cellar"|"bench"|"craft"|"equip"|"stairs"|"nightBrief"|"bar"|"brush"|"closeDoor"|"deposit"|"night1"|"night2"|"dawn"|"finishNight"|"done";
type Topic="all"|"shelter"|"road"|"craft"|"night";
type Item="luchina"|"wood"|"key"|"club"|"brush";
export type ReplayState211A=Readonly<{
 step:Step;hp:number;energy:number;foe:number;strikes:number;keyFound:boolean;retreated:boolean;equipped:boolean;
 items:Readonly<Partial<Record<Item,number>>>;notice:string;introReply?:string;
}>;
type Choice=Readonly<{id:string;label:string;art?:ReplayAsset211A;disabled?:boolean}>;
export const replayTopics211A:ReadonlyArray<{id:Exclude<Topic,"all">;label:string}>=[
 {id:"shelter",label:"Изба и печь"},{id:"road",label:"Опушка и бой"},
 {id:"craft",label:"Клеть и снаряжение"},{id:"night",label:"Возвращение и ночь"},
];
const base=():ReplayState211A=>({step:"wake",hp:100,energy:100,foe:0,strikes:0,keyFound:false,retreated:false,equipped:false,items:{},notice:""});
export function beginReplay211A(topic:Topic="all"):ReplayState211A{
 const s=base();
 if(topic==="road")return {...s,step:"keyBrief",notice:"Пример: печь уже растоплена. Отправимся за учебным ключом."};
 if(topic==="craft")return {...s,step:"fitKey",keyFound:true,items:{key:1},notice:"Пример: учебный ключ уже найден на опушке."};
 if(topic==="night")return {...s,step:"nightBrief",equipped:true,items:{club:1},notice:"Пример: учебная дубина уже в правой руке."};
 return s;
}
const c=(id:string,label:string,art?:ReplayAsset211A,disabled?:boolean):Choice=>({id,label,art,disabled});
const wakeReplies:Record<string,string>={
 where:"— В межевой избе на краю долины, где Чёрный Мор сжимает кольцо. Сначала согреем очаг у левой стены.",
 who:"— Борислав я, последний ученик межевого знахаря. Хранители Межи строили схрон, чтобы удержать подземный разлом.",
 what:"— Нашёл тебя на рассвете у занесённой тропы. В твоём шёпоте слышались слова про колокол и шаги в тумане. Отогреешься — разберёмся.",
 leave:"— За порогом туман и хворь, а у тебя ни огня, ни орудия. Сначала растопи печь.",
};
export const replayItems211A:Readonly<Record<Item,{label:string;art:ReplayAsset211A}>>={
 luchina:{label:"Лучина",art:"tinder"},wood:{label:"Дрова",art:"wood"},key:{label:"Ключ",art:"key"},club:{label:"Суковатая дубина",art:"weapon"},brush:{label:"Хворост",art:"brush"},
};
export type ReplayView211A={lesson:number;title:string;place:string;description:string;art:ReplayAsset211A;speaker?:boolean;foe?:boolean;choices:ReadonlyArray<Choice>};
export function viewReplay211A(s:ReplayState211A):ReplayView211A{
 const room=(lesson:number,title:string,description:string,choices:Choice[],speaker=false):ReplayView211A=>({lesson,title,place:"Изба · личный пролог",description,art:"izba",speaker,choices});
 const road=(title:string,description:string,choices:Choice[],art:ReplayAsset211A="cart",foe=false):ReplayView211A=>({lesson:3,title,place:"Заросшая опушка · учебный поход",description,art,foe,choices});
 const cellar=(lesson:number,title:string,description:string,choices:Choice[]):ReplayView211A=>({lesson,title,place:"Сырая клеть · мастерская",description,art:"cellar",choices});
 const night=(title:string,description:string,choices:Choice[]):ReplayView211A=>({lesson:8,title,place:"Изба · первая ночь",description,art:"night",choices});
 switch(s.step){
  case "wake":return room(1,"Пробуждение","В личном прологе отметка цели ведёт к предмету. Нажми на печь, чтобы подойти к Бориславу.",[c("demo_approach","Подойти к печи","stove")]);
  case "intro":return room(1,"Борислав","— Как самочувствие? Хорошо, что глаза открылись. Я уж думал, придётся греть избу на одного.",[c("demo_where","Где я?"),c("demo_who","Кто ты такой?"),c("demo_what","Что произошло со мной?"),c("demo_leave","Мне нужно выйти отсюда")],true);
  case "introReply":return room(1,"Борислав",s.introReply??"— Сначала огонь.",[c("demo_dialogue","Подойти к растопке","stove")],true);
  case "brief":return room(1,"Согреть очаг","Лучина в сундуке, дрова у стены. Собери их и разожги печь.",[c("demo_brief","Приняться за растопку печи","stove")],true);
  case "stove":return room(2,"Холодная печь","В начале осмотри объект, указанный текущей целью.",[c("demo_inspect","Осмотреть холодную печь","stove")]);
  case "chest":return room(2,"Сундук","В сундуке лежит сухая лучина. В учебной сумке появится только её условная копия.",[c("demo_tinder","Взять лучину из сундука","chest")]);
  case "wood":return room(2,"Припасы у стены","К сухой лучине нужны дрова. Смотри учебную сумку под сценой.",[c("demo_wood","Подобрать дрова","wood")]);
  case "fire":return room(2,"Разжечь печь","Есть лучина и дрова: теперь можно согреть очаг. В настоящем прологе именно это снимает озноб.",[c("demo_fire","Разжечь огонь","stove")]);
  case "keyBrief":return room(3,"Поиски ключа","— Староста вёз ключ от клети через опушку. От телеги остались следы. Отправляйся за ключом, — говорит Борислав.",[c("demo_key_brief","Отправлюсь за ключом","map")],true);
  case "map":return road("Карта опушки","Открой маршрут Заросшей опушки. В настоящем прологе другие локации ещё не требуются.",[c("demo_depart","Выйти на опушку","map")],"map");
  case "trailSelect":return road("Тропа опушки","После выхода выбери точку маршрута. Первую подсказку Борислав дал о телеге старосты.",[c("demo_cart","Телега старосты","map"),c("demo_home_empty","Вернуться в избу")],"map");
  case "cart":return road("Опрокинутая телега","У покосившегося плетня валяется телега старосты. Из кустов выскакивает Шишига, тянясь к связке железа.",[c("demo_fight","Вступить в схватку и отбить ключ старосты","foe",s.energy<12),c("demo_snatch","Ловко вытянуть ключ и уйти из-под удара","key",s.energy<9),c("demo_distract","Отвлечь Шишигу и обыскать телегу позже",undefined,s.energy<6),c("demo_home_empty","Вернуться в избу")],"cart",true);
  case "fight":return road("Первое столкновение","Удар требует 2 силы. Если Шишига устоит, она нанесёт ответный удар. Можно отступить. Здесь цифры — только учебный пример: в настоящем бою урон меняется.",[c("demo_strike","Ударить",undefined,s.energy<2),c("demo_retreat","Отступить"),c("demo_home_empty","Вернуться домой")],"cart",true);
  case "trail":return road("Обратная тропа",s.keyFound||s.retreated?"Можно возвращаться к люку с находкой или следом у тропы.":"Ключ пока не найден. Продолжи поиск у межевого камня или вернись за новым учебным выходом.",[...(s.keyFound||s.retreated?[c("demo_home","Вернуться домой","door")]:[c("demo_stone","Осмотреть межевой камень",undefined,s.energy<3),c("demo_home_empty","Вернуться за новым выходом")])]);
  case "stone":return road("Межевой камень","В траве у камня виден ржавый ключ.",[c("demo_find","Осмотреть находку","key")],"cart");
  case "home":return room(3,"Снова в избе","Учебный ключ у тебя. В настоящей игре команда «Вернуться домой» завершает вылазку; найденное становится доступно после возвращения.",[c("demo_fit","Примерить ключ к люку","hatch")]);
  case "fitKey":return room(3,"Ключ у люка","Примерь найденный на опушке ключ. В нижнюю мастерскую ведёт люк в избе.",[c("demo_fit","Примерить ключ к люку","hatch")]);
  case "hatch":return room(4,"Открыть люк","Ключ подходит. Отпирание и спуск — отдельные действия.",[c("demo_unlock","Отпереть люк","hatch")]);
  case "cellar":return room(4,"Спуск","Учебный люк открыт. Спустись в Сырую клеть.",[c("demo_descend","Спуститься в Сырую клеть","hatch")]);
  case "bench":return cellar(5,"Верстак","В Сырой клети находится первый верстак. В настоящей игре будущие рецепты зависят от открытых станций и материалов.",[c("demo_inspect_bench","Осмотреть верстак","bench")]);
  case "craft":return cellar(5,"Первое ремесло","В прологе Борислав оставил всё нужное для первого орудия. Изготовленная вещь ещё не обязательно надета.",[c("demo_craft","Смастерить суковатую дубину","weapon")]);
  case "equip":return cellar(5,"Снаряжение","Учебная дубина лежит в сумке. В игре надевание переносит оружие в правую руку: только надетое и исправное оружие помогает в бою.",[c("demo_equip","Взять дубину в руку","weapon")]);
  case "stairs":return cellar(6,"Подняться в избу","Снаряжение проверено. Поднимись по лестнице в избу.",[c("demo_up","Подняться по лестнице","hatch")]);
  case "nightBrief":return room(6,"Сборы к первой ночи","— Забери хворост и проверь засов до темноты, — напоминает Борислав.",[c("demo_ready","Можно начинать сборы","door")],true);
  case "bar":return room(6,"Засов","Перед первой ночью проверь дверь, затем подбери хворост у порога.",[c("demo_bar","Проверить засов","door")]);
  case "brush":return room(6,"Хворост у порога","Собери учебный хворост для очага.",[c("demo_brush","Взять хворост у порога","brush")]);
  case "closeDoor":return room(7,"Возвращение","Вернись под крышу и затвори дверь.",[c("demo_close","Затворить дверь","door")]);
  case "deposit":return room(7,"Сложить припасы","Переложи условный хворост из учебной сумки в сундук.",[c("demo_deposit","Сложить хворост в сундук","chest")]);
  case "night1":return night("Скрежет в дубовый засов","В темноте за дверью раздаётся глухой скрежет, словно кто-то проверяет прочность дерева и железа.",[c("demo_watch","Подпереть засов и встать в дозор с дубиной","door"),c("demo_tend","Подбросить жару в печь и подготовить встречу","stove")]);
  case "night2":return night("Холодный морок у окон","Серая дымка скользит по стёклам; в углу становится зябко, несмотря на печь.",[c("demo_breath","Сохранить спокойствие и следить за пламенем"),c("demo_share","Поделиться припасами и перемолвиться с соседями")]);
  case "dawn":return night("Первый рассвет","Сквозь щели сруба пробивается бледный рассвет. Ночь позади, но Чёрный Мор не ушёл.",[c("demo_scout","Собраться с силами и наметить утренний выход"),c("demo_supplies","Проверить припасы, инвентарь и мастерскую")]);
  case "finishNight":return night("Поддержать огонь","В настоящем прологе этот отдельный шаг завершает первую ночь.",[c("demo_finish","Поддерживать огонь до рассвета","stove")]);
  case "done":return room(8,"Учебный путь пройден","Основные действия первого очага повторены. Здесь ничего не выдаётся: учебные вещи и последствия исчезнут при закрытии. Настоящий герой остаётся в том же месте своего пути.",[]);
 }
}
/** Only visible local actions accepted. A stale/foreign command is a no-op. */
export function applyReplay211A(s:ReplayState211A,id:string):ReplayState211A{
 if(!viewReplay211A(s).choices.some(x=>x.id===id&&!x.disabled))return s;
 const to=(step:Step,notice:string,extra:Partial<ReplayState211A>={}):ReplayState211A=>({...s,step,notice,...extra});
 const spend=(n:number)=>Math.max(0,s.energy-n);
 switch(id){
  case "demo_approach":return to("intro","В учебной сцене ты подходишь к печи.");
  case "demo_where":case "demo_who":case "demo_what":case "demo_leave":return to("introReply","",{introReply:wakeReplies[id.slice(5)]});
  case "demo_dialogue":return to("brief","");case "demo_brief":return to("stove","");
  case "demo_inspect":return to("chest","Печь холодная.");
  case "demo_tinder":return to("wood","В учебной сумке — лучина.",{items:{...s.items,luchina:1}});
  case "demo_wood":return to("fire","В учебной сумке — дрова.",{items:{...s.items,wood:1}});
  case "demo_fire":return to("keyBrief","Учебный огонь разгорелся.",{items:{}});
  case "demo_key_brief":return to("map","");
  case "demo_depart":return to("trailSelect","Учебная вылазка началась; выбери точку пути.");
  case "demo_cart":return to("cart","Переход к телеге в учебном примере стоил 3 силы.",{energy:spend(3)});
  case "demo_fight":return to("fight","Шишига бросается из кустов.",{energy:spend(12),foe:45,strikes:0});
  case "demo_snatch":return to("trail","Ключ в учебной сумке, но на руке — царапина.",{energy:spend(9),hp:Math.max(1,s.hp-4),keyFound:true});
  case "demo_distract":return to("trail","Шишига отвлечена; ключ ещё предстоит найти.",{energy:spend(6)});
  case "demo_strike":{
   // Native first prologue encounter: 6–10 unarmed damage, 2 energy,
   // 9 incoming if foe survives. Deterministic illustrative rolls (not live RNG).
   const damage=[8,10,7,9,6,10][s.strikes%6];const foe=Math.max(0,s.foe-damage),energy=spend(2);
   if(!foe)return to("trail","Учебная Шишига отпрянула. Ключ в твоей условной дорожной сумке.",{foe,energy,strikes:s.strikes+1,keyFound:true});
   const hp=Math.max(1,s.hp-9);
   if(hp===1)return to("trail","Едва уцелев, учебный герой отступил на тропу.",{foe:0,energy,hp,retreated:true,strikes:s.strikes+1});
   return to("fight",`Учебный удар −${damage}. Ответный удар −9 здоровья.`,{foe,energy,hp,strikes:s.strikes+1});
  }
  case "demo_retreat":return to("trail","Бой оставлен позади. У травы виден след, по которому можно искать ключ.",{foe:0,retreated:true});
  case "demo_home_empty":return to("map","Учебный выход завершён без ключа. Можно снова потренироваться на отдохнувшем примере.",{hp:100,energy:100,foe:0,strikes:0,retreated:false,keyFound:false});
  case "demo_stone":return to("stone","Ты подходишь к межевому камню.",{energy:spend(3)});
  case "demo_find":return to("trail","Учебная находка отмечена: ключ.",{keyFound:true});
  case "demo_home":return to("home",s.keyFound?"Учебный ключ доставлен в избу.":"После отхода учебный ключ нашёлся в траве у тропы.",{keyFound:true,retreated:false,items:{...s.items,key:1}});
  case "demo_fit":return to("hatch","Учебный ключ подошёл к замку.");
  case "demo_unlock":{const {key:_,...items}=s.items;return to("cellar","В учебной сцене люк открыт; ключ использован.",{items});}
  case "demo_descend":return to("bench","");case "demo_inspect_bench":return to("craft","Верстак осмотрен.");
  case "demo_craft":return to("equip","Учебная дубина изготовлена.",{items:{...s.items,club:1}});
  case "demo_equip":return to("stairs","Учебная дубина в правой руке.",{equipped:true});
  case "demo_up":return to("nightBrief","");case "demo_ready":return to("bar","");case "demo_bar":return to("brush","Засов проверен.");
  case "demo_brush":return to("closeDoor","В учебной сумке — хворост.",{items:{...s.items,brush:2}});
  case "demo_close":return to("deposit","Дверь затворена.");
  case "demo_deposit":{const {brush:_,...items}=s.items;return to("night1","Учебный хворост сложен в сундук.",{items});}
  case "demo_watch":return to("night2","Учебный герой встал у двери.",{energy:spend(10)});
  case "demo_tend":return to("night2","Учебный герой поддержал огонь.",{energy:spend(8)});
  case "demo_breath":return to("dawn","Учебный герой следил за пламенем.",{energy:spend(6)});
  case "demo_share":return to("dawn","Учебный герой согрелся вместе с соседями.",{energy:spend(6)});
  case "demo_scout":return to("finishNight","Учебный герой встретил рассвет.",{energy:Math.min(100,s.energy+20)});
  case "demo_supplies":return to("finishNight","Учебный герой привёл в порядок припасы.",{energy:Math.min(100,s.energy+20)});
  case "demo_finish":return to("done","Учебная ночь завершена. Наград и изменений в игре нет.",{items:{},equipped:false});
  default:return s;
 }
}
