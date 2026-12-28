// Canonical real inventory identities. Never fabricate a template from art.
// Golden thread/Ninth life are committed story motifs, not inventory icons.
export const buffyItemNames246:Readonly<Record<string,string>>={
 story_buffy_yarn:"Лунная пряжа",story_buffy_knot:"Узел Устиньи",story_buffy_fur:"Клочок серой шерсти",
 story_buffy_coal:"Древесный уголь",story_buffy_service:"Знак прислуги",story_buffy_seal:"Медная судебная печать",
 story_buffy_mitten:"Рукавица Феди",story_buffy_mat:"Сухая подстилка",story_buffy_net:"Рыбацкая сеть",
 story_buffy_letter:"Письмо Устиньи",story_buffy_knife:"Нож Велеса",story_buffy_needle:"Игла Пелагеи",story_buffy_warmer:"Грелка Борислава",
 story_buffy_safe_net:"Безопасная рыбацкая сеть",story_buffy_swallow:"Ласточка",story_buffy_whistle:"Медный свисток",
 story_buffy_double_mitten:"Двойная рукавица",
};
const exactBuffyIcons246=new Set(["story_buffy_yarn","story_buffy_knife","story_buffy_warmer","story_buffy_whistle","story_buffy_coal","story_buffy_double_mitten","story_buffy_fur","story_buffy_knot","story_buffy_letter","story_buffy_mat","story_buffy_mitten","story_buffy_needle","story_buffy_net","story_buffy_safe_net","story_buffy_seal","story_buffy_service","story_buffy_swallow"]);
export function buffyIcon246(code:string,approved:boolean):string|null{
 return approved&&exactBuffyIcons246.has(code)?"/assets/buffy246/"+code+".webp":null;
}
