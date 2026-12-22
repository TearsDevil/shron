import {visitedJourney163,routeArt163,type JourneyMap163} from "./journeyMap163";
import "./world163.css";

export function JourneyMapNotes163({journey,selection}:{journey:JourneyMap163;selection?:string}){
 const all=visitedJourney163(journey);
 const here=!selection||selection===journey.currentId;
 const rows=here?all:all.filter(row=>row.regionId===selection);
 return <section className="world163-journey-notes" aria-label="Сведения о пути" data-journey-notes163>
  {here&&<>
    <div className="world163-current-label" data-journey-location163={journey.currentId}>Ты здесь · {journey.region}</div>
    {journey.goal&&<div className="world163-objective" data-journey-objective163>
      <strong>Текущая цель</strong><p>{journey.goal.action}</p><small>{journey.goal.why}</small>
    </div>}
    {journey.event?.title&&<p data-journey-event163>Сейчас: {journey.event.title}</p>}
    {journey.progress&&<p>Пройдено решений: <b>{journey.progress.value} / {journey.progress.max}</b></p>}
  </>}
  <div className="world163-history">
   <h4>Посещённые места · {rows.length}</h4>
   {rows.length?<ol>{rows.map(row=><li key={row.index+":"+row.id} data-journey-visited163={row.id}>
     <span>{row.title}</span>{row.regionId&&routeArt163(row.regionId)&&<small>{routeArt163(row.regionId)?.label}</small>}
   </li>)}</ol>:<p>{here?"Путь только начался — пока ничего не осмотрено.":"В этом походе здесь ещё нет отмеченных мест."}</p>}
  </div>
  {here&&!!journey.paths?.length&&<div><h4>Доступные тропы</h4>
    <ul className="world163-plain-list">{journey.paths.map(path=><li key={path.id}>{path.name}</li>)}</ul>
  </div>}
  {here&&!!journey.landmarks?.length&&<div><h4>Известные ориентиры</h4>
    <ul className="world163-plain-list">{journey.landmarks.map(point=><li key={point.id}>{point.title}</li>)}</ul>
  </div>}
  <p className="world163-map-caption">Сведения о текущем походе. Карта ничего не тратит и не перемещает героя.</p>
 </section>;
}
