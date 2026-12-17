const encounterArt: Record<string, string> = {
  EVT_060_MIRE_BOUNDARY_PILE: "/assets/060/mire-pile-art022.webp",
};
const clueArt: Record<string, string> = {
  clue_starosta_pile_found: "/assets/060/mire-strap-art022.webp",
};

export function mireEncounterArt(eventId?: string) {
  return eventId ? encounterArt[eventId] : undefined;
}

export function MireClueIcon({id}: {id?: string}) {
  const src = id ? clueArt[id] : undefined;
  return src ? <img className="mire-clue-icon" src={src} width={32} height={32} alt=""/> : null;
}
