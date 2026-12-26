/** Presentational map only: an expression belongs to the currently returned
 * utterance, never a choice label, hidden evaluation or future result. */
export const borislavExpressions219=["welcome","concern","anger","smile","secret","grief","warning","tired"] as const;
export type BorislavEmotion219=typeof borislavExpressions219[number];
const prologue:Readonly<Record<string,BorislavEmotion219>>={
 prologue_wake:"welcome",
 node_where_am_i:"concern",
 node_who_are_you:"secret",
 node_what_happened:"concern",
 node_need_to_leave:"anger", // Stern answer after the hero explicitly tried to leave.
 node_stove_briefing:"warning",
 node_key_riddle:"tired", // Exhausted recollection of the starosta's journey, not his fate.
 node_first_expedition_briefing:"warning",
};
export function prologueEmotion219(id?:string):BorislavEmotion219{return (id&&prologue[id])||"welcome";}
export function voiceEmotion219(scene:{id:string;text:string;status:string;response?:string|null;lines?:{speaker:string;emotion?:string;text:string}[]},line?:{speaker:string;emotion?:string;text:string}):BorislavEmotion219{
 const byId:Readonly<Record<string,BorislavEmotion219>>={
  meet_borislav:"secret",first_workbench:"welcome",first_expedition:"warning",gatekeeper_warning:"warning",gatekeeper_return:"smile",ridge_witness_note:"secret",
  "elder:intro":"tired","elder:errand":"concern","elder:trusted":"secret","elder:done":"tired",
 };
 // Only the confirmed answer actually shown in the returned scene may express
 // grief at the lost child. Future selectable responses are never consulted.
 if(scene.status==="completed"&&scene.response?.includes("детское рукавичье"))return "grief";
 const byLine:Readonly<Record<string,BorislavEmotion219>>={"спокойно":"welcome","внимательно":"concern","сдержанно":"tired","настороженно":"warning","с облегчением":"smile","серьёзно":"secret","гневно":"anger","печально":"grief"};
 const mood=scene.status==="completed"?scene.lines?.find(x=>x.speaker==="Борислав")?.emotion:line?.speaker==="Борислав"?line.emotion:undefined;
 return byId[scene.id]??(mood?byLine[mood]:undefined)??"welcome";
}
export function mireEmotion219(scene:{stage:string;outcome?:string;text:string}):BorislavEmotion219{
 if(scene.stage==="brief")return "concern";
 if(scene.stage==="prepare")return scene.text.startsWith("Не горячись")?"anger":"warning";
 if(scene.stage==="debrief")return scene.outcome==="A_FULL"?"smile":scene.outcome==="D_DEFEAT"?"concern":scene.outcome==="C_RETREAT"?"tired":"concern";
 return "welcome";
}
export function mireReportEmotion219(text:string):BorislavEmotion219{return text.startsWith("Казалось, если закрыть гать")?"grief":"tired";}
export function replayEmotion219(step:string,reply?:string):BorislavEmotion219{
 if(step==="introReply"){
  if(reply?.startsWith("— За порогом"))return "anger";
  if(reply?.startsWith("— Борислав я"))return "secret";
  return "concern";
 }
 return step==="brief"||step==="nightBrief"?"warning":step==="keyBrief"?"tired":"welcome";
}
