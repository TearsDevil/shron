import {useState,type ReactNode} from "react";
import {TravelIcon} from "./TrailIcon095";
import "./journeyRemains155.css";
import {Goods} from "./Artwork";

export type JourneyRemains155Data = {
  name: string;
  cause: string;
  epitaph: string;
  ageHours: number;
  description: string;
  detail?: string;
  status: "offered" | "claimed" | "passed" | "empty" | "full" | "expired";
  loot?: {code: string; name: string; quantity: number}[];
};

const outcomes: Record<Exclude<JourneyRemains155Data["status"], "offered">, string> = {
  claimed: "Добыча забрана",
  passed: "Вы прошли мимо",
  empty: "Здесь больше ничего нет",
  full: "Добыча не помещается. Вещи остались на месте.",
  expired: "Следы уже исчезли",
};

function ageText(hours: number) {
  if (hours < 1) return "Меньше часа назад";
  const count = Math.floor(hours);
  const last = count % 10;
  const teens = count % 100 >= 11 && count % 100 <= 14;
  const unit = !teens && last === 1 ? "час" : !teens && last >= 2 && last <= 4 ? "часа" : "часов";
  return `${count} ${unit} назад`;
}

export function JourneyRemains155({data, actions, onHide}: {data: JourneyRemains155Data; actions: ReactNode; onHide: () => void}) {
  const interactive = data.status === "offered" || data.status === "full";
  return <aside className="journey155-find" aria-label="Останки выжившего" data-remains155-state={data.status}>
    <div className="journey155-reading">
      <div className="journey155-heading">
        <h3>Последний след</h3>
        <span>{ageText(data.ageHours)}</span>
        <button type="button" className="journey155-fold" onClick={onHide} aria-label="Свернуть находку">Свернуть</button>
      </div>
      <p>{data.description}</p>
      <dl>
        <div><dt>Имя</dt><dd>{data.name}</dd></div>
        <div><dt>Причина гибели</dt><dd>{data.cause}</dd></div>
      </dl>
      {data.epitaph && <blockquote>«{data.epitaph}»</blockquote>}
      <div role="status">
        {data.status !== "offered" && <strong>{outcomes[data.status]}</strong>}
        {data.detail && <p>{data.detail}</p>}
        {data.status === "claimed" && !!data.loot?.length && <ul className="journey155-loot" aria-label="Полученные предметы">
          {data.loot.map(({code, name, quantity}) => <li key={code}><Goods code={code} name={name}/> <span>×{quantity}</span></li>)}
        </ul>}
      </div>
    </div>
    {interactive && <div className="journey155-actions">{actions}</div>}
  </aside>;
}

export function JourneyRemains155Chapter({data, revision, busy, send, inline=false}: {
  data: JourneyRemains155Data; revision: number; busy: boolean; send: (action: string) => void; inline?: boolean;
}) {
  const [folded,fold]=useState<number>();
  return <div className={inline?"journey155-inline":"journey155-scene"}>
    {folded===revision
      ? <button className="journey155-fold journey155-reopen" type="button" onClick={()=>fold(undefined)}>Последний след</button>
      : <JourneyRemains155 data={data} onHide={()=>fold(revision)} actions={<>
        <button className="journey155-button" type="button" data-remains155-action="search" disabled={busy}
          onClick={()=>send("expedition.remains.search")}><TravelIcon name="eye"/>Обыскать останки</button>
        <button className="journey155-button" type="button" data-remains155-action="pass" disabled={busy}
          onClick={()=>send("expedition.remains.pass")}><TravelIcon name="road"/>Пройти мимо</button>
      </>}/>}
  </div>;
}
