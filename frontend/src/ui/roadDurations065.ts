/** Presentation only: the four established numeric modes stay unchanged.
 * Length order differs from server index order (10 before 15); neither
 * old format names nor the number of points/decisions is shown to players.
 */
export const ROAD_DURATIONS_065=[
  {mode:0,label:"Ближняя тропа"},
  {mode:1,label:"Обычная дорога"},
  {mode:3,label:"Дальний обход"},
  {mode:2,label:"Долгое странствие"},
] as const;
export function roadDurations065(formatCount:number){
  return ROAD_DURATIONS_065.filter(({mode})=>mode<formatCount);
}
export type RoadDuration065={mode:number;label:string;action:()=>void};
