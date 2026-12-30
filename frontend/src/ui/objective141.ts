import type {ChronicleProjection097} from "./chronicle097Data";

type Step = ChronicleProjection097["objective"];
type Kind="map"|"elder"|"mire"|"ridge"|"bed"|"fixture"|"dialogue"|"trail"|"floor172"|"grave173"|"floor174"|"memory175"|"floor176"|"starosta177"|"shrine178"|"leshy179"|"rune193";
export type Objective141={id:string;where:string;action:string;why:string;kind:Kind;target?:string;mapId?:string};
export type Evidence171={title:string;text:string;kind?:"fact"|"hypothesis"|"memory";refutedBy?:string;status?:string};
export type Campaign171={
 purpose276?:string;
 chapter:{id:"hearth"|"mire"|"ridge"|"butchery"|"graveyard"|"smeltery"|"memory"|"herbalist"|"starosta"|"shrine"|"leshy"|"rune"|"hearth276"|"banks281";number:number;title:string};
 goal:Objective141|null;progress:{done:number;total:number};recap:string;
 steps:{id:string;title:string;summary?:string;done:true;chapter:number}[];
 clues:Evidence171[];characters:{title?:string;name:string;text:string}[];
 investigation227?:{facts:Evidence171[];characters:{name:string;text:string}[];questions:string[];recent:{title:string;text:string}[]};
 decisions:{title:string;text:string}[];complete:boolean;destination?:{name:string;action:string;where:string;text:string};blocked?:string;relic?:{id?:string;title?:string;text?:string;record?:string;status?:string;decision?:string|null;traceKnown?:boolean;restoration?:string};
};
type Facts={
 done:boolean;stage:number;room:string;firstEvening224?:boolean;
 action?:string;target?:string;label?:string;
 dialogue?:unknown; opening142?:boolean; guide142?:boolean; dialogueId142?:string; nightPhase217?:"night"|"dawn";
 edge?:{title?:string;complete?:boolean;exhausted?:boolean;enemy:number;event?:unknown;mire?:string;paths?:unknown[];road?:boolean};
 mireStory?:{canOpen:boolean};ridgeStory?:{canOpen:boolean};mire?:{stage:string};
 chronicleBook?:ChronicleProjection097;campaign171?:Campaign171;
};
const prologueReasons:Record<number,string>={
 1:"Согреться и оглядеться.",2:"Согреть избу до ночи.",3:"Найти ключ к нижнему ярусу.",
 4:"Открыть доступ к мастерской.",5:"Подготовить первое оружие.",6:"Подготовить избу к ночи.",
 7:"Убрать припасы в укрытие.",8:"Пережить ночь у очага."
};
const guidance142:Record<string,string>={
 stove_inspected:"Проверь, не остались ли угли.",
 tinder_collected:"Сухая лучина займётся первой.",
 firewood_collected:"Без дров лучина сгорит впустую.",
 stove_lit:"Лучина и дрова уже при тебе.",
 hatch_unlocked:"Ключ ведёт в мастерскую.",
 workbench_inspected:"Здесь можно собрать первое оружие.",
 first_weapon_crafted:"Собери дубину на верстаке.",
 first_weapon_equipped:"Дубина в сумке не защищает. Возьми её в руку.",
};
const names:Record<string,string>={stove:"Изба · печь",chest:"Изба · сундук",door:"Изба · дверь",south_east:"Изба · поленница",
 hatch_stand:"Изба · люк",stairs:"Сырая клеть · лестница",workbench:"Сырая клеть · верстак"};
const home:Record<Exclude<Step,"return"|"travelling">,Omit<Objective141,"id">>={
 forest:{where:"Карта · Чернолесье",action:"Разведать Чернолесье",why:"Выполнить поручение Борислава.",kind:"map",mapId:"REG_045_BLACKWOODS"},
 recover:{where:"Изба · лежанка",action:"Восстановить силы",why:"Рана ещё заживает. Отдохни перед выходом.",kind:"bed"},
 mire_talk:{where:"Изба · Борислав",action:"Поговорить о старой гати",why:"Узнать, что искать в Топи.",kind:"elder"},
 mire_legacy:{where:"Карта · Гнилая Топь",action:"Собраться к старой гати",why:"Осмотреть межевую сваю.",kind:"map",mapId:"REG_045_ROTTEN_MIRE"},
 mire_report:{where:"Гнилая Топь · расследование",action:"Доложить Бориславу",why:"Рассказать, что удалось узнать на гати.",kind:"mire",mapId:"swamp_gate"},
 mire_claim:{where:"Гнилая Топь · расследование",action:"Забрать награду",why:"Если сумка полна, освободи место перед получением.",kind:"mire",mapId:"swamp_gate"},
 mire:{where:"Карта · старая гать",action:"Расследовать следы у гати",why:"Восстановить историю переправы.",kind:"map",mapId:"swamp_gate"},
 mire_resume:{where:"Гнилая Топь · старая гать",action:"Продолжить расследование",why:"Начатый путь сохранён.",kind:"mire",mapId:"swamp_gate"},
 ridge:{where:"Карта · Сухой Кряж",action:"Исследовать Сухой Кряж",why:"Продолжить открытую главу.",kind:"map",mapId:"belltower"},
 ridge_resume:{where:"Сухой Кряж",action:"Продолжить путь на Кряже",why:"Начатый путь сохранён.",kind:"ridge",mapId:"belltower"},
 ridge_report:{where:"Сухой Кряж · отчёт",action:"Доложить о Кряже",why:"Передать Бориславу найденные сведения.",kind:"ridge",mapId:"belltower"},
 free:{where:"Карта долины",action:"Выбрать дорогу",why:"Открытые маршруты остаются доступны.",kind:"map"}
};
export function objective141(s:Facts|undefined):Objective141|undefined{
 if(!s)return;
 const step=s.chronicleBook?.objective;
 if(s.edge){
  const e=s.edge,where=e.title??"Заросшая опушка";
  const returning=step==="return"||(!e.event&&!e.enemy&&(e.complete||e.mire==="return"||e.exhausted||e.road&&!e.mire&&Array.isArray(e.paths)&&!e.paths.length));
  if(e.enemy)return {id:"trail-enemy",where,action:"Решить, как пройти встречу",why:"Выбрать доступное действие или отступить.",kind:"trail",target:"strike"};
  if(e.event)return {id:"trail-event",where,action:"Разобраться с находкой",why:"Оглядеться и выбрать следующий шаг.",kind:"trail"};
  if(returning)return {id:"return",where,action:"Вернуться в избу",why:"Завершить путь и отнести находки.",kind:"trail",target:"home"};
  if(!s.done&&s.campaign171?.goal?.target==="home")return s.campaign171.goal;
  return {id:"travelling",where,action:"Продолжить путь",why:s.done?"Выбрать следующий шаг.":s.firstEvening224&&s.stage!==3?"Собрать припасы и вернуться к очагу.":s.firstEvening224?"Найти ключ и собрать сук с лыком.":"Отыскать ключ старосты.",kind:"trail",target:e.road?"path":undefined};
 }
 if(!s.done){
  if(s.opening142)return {id:"approach_stove142",where:"Изба · печь",action:"Подойти к печи",why:"У очага ждёт Борислав.",kind:"fixture",target:"stove"};
  const why=(s.guide142&&s.action?guidance142[s.action]:undefined)??prologueReasons[s.stage]??"Продолжить начатый шаг.";
  if(s.guide142&&s.action==="depart"&&!s.dialogue)return {id:"depart",where:"Карта · Заросшая опушка",
   action:s.firstEvening224&&s.stage!==3?"Собрать припасы на опушке":"Найти ключ старосты",why:s.firstEvening224&&s.stage!==3?"Знакомая тропа ведёт обратно к огню.":s.firstEvening224?"По дороге собери сук и лыко для оружия.":"Начни поиски у телеги.",kind:"map",mapId:"overgrown_edge"};
  if(s.dialogue)return {id:"prologue-dialogue",where:s.room==="cellar_1"?"Сырая клеть":"Изба",action:s.stage===8?(s.nightPhase217==="dawn"?"Встретить рассвет":"Ответить на ночную тревогу"):"Выслушать Борислава",why:s.nightPhase217==="dawn"?"Ночь позади: пора решить, с чего начать утро.":why,kind:"dialogue"};
  if(s.action&&s.label)return {id:s.action,where:names[s.target??""]??"Изба",action:s.label,why:s.nightPhase217==="dawn"?"Ночь позади: проверь очаг.":why,kind:"fixture",target:s.target};
  return;
 }
 if(!step||step==="return"||step==="travelling")return;
 let row=home[step];
 if(step==="mire_report"&&!s.mireStory?.canOpen&&s.mire?.stage==="debrief")
  row={...row,where:"Изба · Борислав",kind:"elder",mapId:undefined};
 const inquiry=s.chronicleBook?.chapter145?.current;
 if(inquiry&&step.startsWith("mire")){
  // Keep the existing actionable label and target, add the current investigation topic.
  row={...row,why:`${inquiry.number}/8 · ${inquiry.title}`};
 }
 if(s.room==="cellar_1"){
  return {id:step,where:"Сырая клеть · лестница",action:"Подняться в избу",why:row.action+".",kind:"fixture",target:"stairs",mapId:row.mapId};
 }
 return {id:step,...row};
}

/** Campaign goal is independent of the current optional activity. Prologue
 * guidance (including skip-inspection shortcuts) remains locally contextual. */
export function campaignObjective171(s:Facts|undefined):Objective141|undefined{
 if(!s)return;
 if(!s.done){
  // Optional local inspection skips remain legitimate teaching navigation.
  if(s.action?.startsWith("skip_"))return objective141(s);
  return s.campaign171?.goal??objective141(s);
 }
 return s.campaign171 ? s.campaign171.goal??undefined : objective141(s);
}
