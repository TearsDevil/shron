import {partLabel130,weatherLabel130,type Conditions130} from "./conditions";

const mark={
 dawn:"M3 16h18m-14-2a5 5 0 0 1 10 0M12 3v3M5 8l2 2m10 0 2-2",
 day:"M12 3v2m0 14v2M3 12h2m14 0h2M6 6l1.5 1.5m9 9L18 18m0-12-1.5 1.5m-9 9L6 18m11-6a5 5 0 1 1-10 0 5 5 0 1 1 10 0",
 dusk:"M3 16h18m-14-2a5 5 0 0 1 10 0M8 20h8M5 8l2 2m10 0 2-2",
 night:"M19 16a8 8 0 0 1-11-11 8 8 0 1 0 11 11zm-2-9v4m-2-2h4",
 clear:"M3 15h15a3 3 0 1 0-1.8-5.4 4.7 4.7 0 0 0-8.8 1.6A2.4 2.4 0 0 0 3 15z",
 rain:"M4 13h15a2.5 2.5 0 1 0-2-4 5 5 0 0 0-9 1 2.8 2.8 0 0 0-4 3zm4 3-2 4m7-4-2 4m7-4-2 4",
 fog:"M4 8h13M3 12h18M6 16h14M4 20h10",
 wind:"M3 8h13c4 0 4-5 0-5m-13 9h17m-17 4h11c4 0 4 5 0 5",
 storm:"M4 13h14a3 3 0 1 0-2-5 5 5 0 0 0-9 2 2.5 2.5 0 0 0-3 3zm9 1-3 4h4l-3 4",
} as const;
export function WorldBadge130({conditions,location}:{conditions:Pick<Conditions130,"part"|"weather">;location:"cabin"|"map"|"route"}){
 const title=partLabel130[conditions.part]+" · "+weatherLabel130[conditions.weather];
 return <span className="shron130-badge" data-world130={location} data-part={conditions.part} data-weather={conditions.weather}
   aria-label={title} title={title} role="img">
   {[conditions.part,conditions.weather].map(key=><svg key={key} viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={mark[key]}/></svg>)}
 </span>;
}
