const paths={
 road:"M4 20l5-7 5-2 5-7M10 20l3-4 5-2 4-5M4 7l4-3 3 2",
 bag:"M8 5h8l-1 5 5 7v4H4v-4l5-7-1-5zm1 5h6M10 15h4",
 blade:"M4 20l6-6m-2-3 5 5m-2-4 8-8 2-1-1 4-7 7M3 19l2 2",
 home:"M3 11l9-8 9 8m-3-1v11H6V10m4 11v-6h4v6",
 fire:"M14 3c1 5-4 5-2 9l4-3 3 6a7 7 0 0 1-14 0c0-3 2-6 4-7 0 3 1 4 2 4",
 eye:"M2 12s4-6 10-6 10 6 10 6-4 6-10 6-10-6-10-6zm13 0a3 3 0 1 1-6 0 3 3 0 0 1 6 0z",
 back:"M8 5l-5 5 5 5m-5-5h12a5 5 0 0 1 0 10h-3",
 close:"M6 6l12 12M18 6 6 18",
 map:"m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zm6-3v15m6-12v15",
 note:"M5 5h11a2 2 0 1 1 0 4h-1v9a2 2 0 1 1-2-2m-8-3V5m0 8h6m-6 4h4",
 hand:"m5 13 3 3m0 0V6a1 1 0 0 1 2 0v5-6a1 1 0 0 1 2 0v6-5a1 1 0 0 1 2 0v5-3a1 1 0 0 1 2 0v4l2-2 2 1-4 8H9z",
 ear:"M6 11a6 6 0 0 1 12 0c0 3-3 4-4 6s-1 4-4 4c-2 0-3-2-3-4m3-6a2 2 0 1 1 3 2l-1 2",
 flask:"M9 3h6m-5 0v7l-5 8a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-8V3M7 16h10",
} as const;

export type TrailIconName=keyof typeof paths;
export function TravelIcon({name}:{name:TrailIconName}){
 return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.55" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name]}/></svg>;
}

export function travelVerb(id:string,label:string):TrailIconName{
 if(id==="mire:light"||/подсвет|пламя|факел|фонар|поджечь/.test(label.toLowerCase()))return "fire";
 if(id==="mire:retreat"||/отступ|обойти|оставить/.test(label.toLowerCase()))return "back";
 if(id==="mire:listen"||/прислуш|слушать/.test(label.toLowerCase()))return "ear";
 if(/срубить|удар|разрубить|перерезать/.test(label.toLowerCase()))return "blade";
 if(/выпить|осушить|отвар|настой/.test(label.toLowerCase()))return "flask";
 if(/снять|вытащ|поднять|собрать|обыскать|потянуть/.test(label.toLowerCase()))return "hand";
 if(/идти|перейти|спуститься|подойти/.test(label.toLowerCase()))return "road";
 return "eye";
}
