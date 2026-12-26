/** Exact, current native encounters only: an object illustrates the *given* scene,
 * never an unreached outcome or the answer to a puzzle. Every advertised choice
 * retains its original server command and equal presentation. */
export const exploration225:Readonly<Record<string,{art:string;name:string;scale:number}>>={
 "EVT_045_R1A_BW_07":{art:"jaw_trap", name:"Капкан",scale:29},
 "EVT_045_R1A_BW_09":{art:"stone_cache",name:"Кладка под валуном",scale:32},
 "EVT_045_DV_01":{art:"chest",name:"Сундук",scale:31},
 "EVT_045_DV_10":{art:"footprints",name:"Следы на площади",scale:28},
 "EVT_122_MIRE_LANTERN":{art:"lantern",name:"Огонёк у камышей",scale:17},
 "PROP_042_EVT_OE_07":{art:"tinder_stump",name:"Трутовик на пне",scale:27},
 "PROP_042_EVT_OE_09":{art:"jaw_trap",name:"Капкан",scale:29},
 "PROP_042_EVT_OE_13":{art:"drag_marks",name:"Следы волочения",scale:29},
 "PROP_042_EVT_OE_14":{art:"stone_cache",name:"Каменная плита",scale:32},
 "PROP_042_EVT_OE_16":{art:"snare",name:"Силок",scale:30},
};
export function encounterObject225(id?:string) {
 return id&&Object.hasOwn(exploration225,id)?exploration225[id]:undefined;
}
