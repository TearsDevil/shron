import type {TrailIconName} from "../ui/TrailIcon095";

export type CoopArt = TrailIconName | `${number}_${string}`;

/** Decode only the player's visible choice label, never hidden outcomes or opaque option IDs. */
export function choiceArt157a(label:string):CoopArt {
 const text=label.toLowerCase().replaceAll("ё","е");
 if(/нарушить договор|бросить обузу|свалить на|упрекнуть/.test(text))return "24_betrayal";
 if(/доверить|поклясться|подтвердить союз|сдержать слово/.test(text))return "25_trust";
 if(/промолчать|умолчать|скрыть|спрятать|при себе|не раскрывать|в памяти|себе$/.test(text))return "20_secret";
 if(/позвать напарника|подать руку|прикрыть обоих|подхватить раненого|поддержать|спутника|вывести обоих|товарища|выбраться вместе/.test(text))return "18_help";
 if(/предупред|предостер|предложить|рассказать|сказать|сигнал|подать знак|дать знак|отозваться|окликнуть|окр[ии]к|указать/.test(text))return "19_whisper";
 if(/вслух|записк|записа|летопис|помету|пометить|метку|схему|отметить|клеймо|обозначить|печать/.test(text))return "note";
 if(/свет|огонь|огня|факел|фонар|угл[ие]|плам|костер|разжечь/.test(text))return "fire";
 if(/слуш|зов|тиши|уши|переклич|звон|простуч|хлопнуть/.test(text))return "ear";
 if(/подожд|дождаться|остановить|остановиться|остаться|пауз|считать/.test(text))return "21_wait";
 if(/отступ|отойти|отскочить|обойти|обход|повернуть назад|уйти|бежать|скрыт[ь]?ся/.test(text))return "back";
 if(/путь|троп|шаг|на левой|на правой|спуск|спуститься|подниматься|свернуть|идти|смелее|подойти|прыгнуть|выйти/.test(text))return "road";
 if(/провер|осмотр|след|сверить|наблюд|выглянуть|искать|смотреть|оценить/.test(text))return "eye";
 if(/забрать|взять|кошел|сум|св[её]рток|снаряж|тюк|ящик|груз/.test(text))return "bag";
 if(/сруб|разруб|перерез|вырез|удар|расчистить/.test(text))return "blade";
 return "hand";
}

/** Equal visual verbs may be intentional, but neighboring options need distinct silhouettes. */
export function coopChoiceArt157a(labels:readonly string[]):CoopArt[] {
 const used=new Set<CoopArt>();
 return labels.map(label=>{
   const primary=choiceArt157a(label);
   const family:Partial<Record<CoopArt,CoopArt[]>>={
     road:["map","back"], back:["road","map"], eye:["note","ear"], note:["eye","hand"],
     hand:["bag","eye"], bag:["hand","note"], "20_secret":["19_whisper","bag"],
     "18_help":["17_partner","hand"], "19_whisper":["note","ear"], "21_wait":["eye","hand"],
   };
   const choices=[primary,...(family[primary]??[]),"hand","eye","note","map","bag"] as const;
   const icon=choices.find(icon=>!used.has(icon))??primary;
   used.add(icon);
   return icon;
 });
}
