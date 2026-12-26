"""Player-private observations, recorded only by live combat commands."""
from dataclasses import dataclass

from app.domains.combat import enemies_063, gatekeeper_063, hunt_tactics_088, ridge_067
from app.domains.world import hunt087, hunt_trophies088, mire063, ridge067


@dataclass(frozen=True)
class Profile:
    id: str
    title: str
    lore: str
    guide: str
    trophy: dict[str, str] | None = None
    repeatable: bool = True


_mire = {
    "bog_wraith": "Болотник с палицей. Его тяжёлая поступь слышна ещё до удара.",
    "mavka": "Мавка путает не только тропу: её морок отнимает силы.",
    "pilot_leech": "Пиявочник затаивается у воды и бросается из укрытия.",
    "pilot_marsh_hunter": "Ловчий выжидает в стойке, чтобы ответить на удар.",
}
_ridge = {
    "slope_wolf": ("Волк подкарауливает путников на крутом склоне.", "Укройся при прыжке; меняй позицию, когда волк заходит сбоку."),
    "bell_raven": ("Крик ворона разносится над камнями и предупреждает о налёте.", "Уйди за камни при крике, защищайся при нырке."),
    "boundary_guard": ("На старой дороге сторож встречает незваных гостей сомкнутой стойкой.", "Обойди стойку сбоку и ставь защиту против прямого выпада."),
    "frost_wanderer": ("Странник появляется в ледяной пыли Сухого Кряжа.", "Укрывайся от порывов; бей, пока странник переводит дух."),
    "lost_watchman": ("Дозорный сбился с пути на Кряже и держит оружие наготове.", "От выпада защищайся, а обманный замах обходи сбоку."),
    ridge_067.BOSS: ("У колокольни стоит тот, кто ищет путников по звуку.", "Следи за намерениями: используй укрытие против звона и меняй позицию при широком замахе."),
}
PROFILE_LIST = (
    Profile("shishiga", "Шишига", "Взъерошенная лесная нежить, путающая тропы на опушке.",
            "Удар требует сил. Возьми исправное оружие или отступи, пока не иссякли силы.", repeatable=False),
    *(Profile(key, enemies_063.PROFILES[key]["name"], lore, enemies_063.PROFILES[key]["note"], repeatable=False)
      for key, lore in _mire.items()),
    Profile(mire063.BOSS, gatekeeper_063.NAME, "Смотритель старой гати не покинул переправу.",
            "Береги силы для замахов. Не бей тяжёлым ударом в выставленный щит.", mire063.TROPHY, repeatable=False),
    *(Profile(key, ridge_067.PROFILES[key][0], lore, guide,
              ridge067.TROPHY if key == ridge_067.BOSS else None, repeatable=False)
      for key, (lore, guide) in _ridge.items()),
)
# The new story profile is the very same canonical entity as the old raid.
# Retain the twelve pre-existing undiscovered slots; do not reveal a new slot
# on Production before the player actually encounters the approved chapter.
LESHY = Profile("leshy_bonebreaker", "Леший-Костолом",
                "Древний хозяин бурелома; он защищает границу, а не охотится ради развлечения.",
                "Следи за переносом веса, освобождайся от корней и используй окно после тяжёлого удара.",
                repeatable=False)
PROFILES = {profile.id: profile for profile in (*PROFILE_LIST, LESHY)}
assert set(_mire) == set(mire063.VICTORY_LOOT)
assert set(_ridge) == (set(ridge_067.PROFILES) - {LESHY.id, ridge_067.KEEPER, ridge_067.SCRIBE})


def observe(character, profile_id: str, attempt: dict, *, won: bool = False) -> None:
    """Track one real attempt under the same row lock and commit as combat."""
    if profile_id not in PROFILES:
        return
    marker = attempt.get("bestiary084") or {}
    seen = not marker.get("seen")
    win = won and not marker.get("won")
    if not (seen or win):
        return
    old = character.bestiary084 or {}
    previous = old.get(profile_id) or {}
    character.bestiary084 = {**old, profile_id: {
        "encounters": previous.get("encounters", 0) + int(seen),
        "wins": previous.get("wins", 0) + int(win),
    }}
    attempt["bestiary084"] = {"seen": True, "won": bool(won or marker.get("won"))}


# Ordinary hunts are separate progression. Story bosses and tutorials are never
# granted as repeatable targets by a bestiary record.
HUNT_IDS = frozenset(_mire) | (frozenset(_ridge) - {ridge_067.BOSS})
HUNT_PROGRESS_KEY = "_hunts087"
HUNT_ATTEMPT_KEY = "_bestiary087"
HUNT_MILESTONES = (1, 3, 5, 10, 25)


def observe_hunt(character, profile_id: str, attempt: dict, *, won: bool = False) -> None:
    """Record a private server-owned hunt, under the same lock/commit as combat."""
    if profile_id not in HUNT_IDS:
        return
    marker = attempt.get(HUNT_ATTEMPT_KEY) or {}
    # Do not let an accidentally reused attempt update a different profile.
    if marker and marker.get("foe") != profile_id:
        return
    seen = not marker.get("seen")
    win = won and not marker.get("won")
    if not (seen or win):
        return
    old = character.bestiary084 or {}
    hunts = old.get(HUNT_PROGRESS_KEY) or {}
    previous = hunts.get(profile_id) or {}
    character.bestiary084 = {**old, HUNT_PROGRESS_KEY: {**hunts, profile_id: {
        "encounters": previous.get("encounters", 0) + int(seen),
        "wins": previous.get("wins", 0) + int(win),
    }}}
    attempt[HUNT_ATTEMPT_KEY] = {"foe": profile_id, "seen": True,
                                "won": bool(won or marker.get("won"))}


def hunt_view(profile: Profile, progress: dict) -> dict:
    wins = progress.get("wins", 0)
    trophy = hunt_trophies088.TROPHIES[profile.id]
    material = hunt087.REWARDS[profile.id][1]
    notes = (
        (1, "acquaintance", "Первая победа в вылазке записана в бестиарий."),
        (3, "behavior", profile.lore),
        (5, "tactic", hunt_tactics_088.PROFILES[profile.id][2]),
        (10, "loot", f"Обычная добыча: {material}. Редкая: {trophy.name}. Шанс за победу: {trophy.chance}%."),
        (25, "mastery", "Знаток вылазок: одержано 25 побед над этим противником."),
    )
    return {
        "encounters": progress.get("encounters", 0), "wins": wins,
        "milestone": next((step for step in reversed(HUNT_MILESTONES) if step <= wins), None),
        "nextMilestone": next((step for step in HUNT_MILESTONES if step > wins), None),
        "milestones": list(HUNT_MILESTONES),
        "notes": [dict(at=at, kind=kind, text=text) for at, kind, text in notes if wins >= at],
    }


def view(observations: dict | None, owned: set[str]) -> dict:
    entries = []
    observed = observations or {}
    hunts = observed.get(HUNT_PROGRESS_KEY) or {}
    # Numeric slots are not game IDs and expose no unrevealed enemy metadata.
    profiles=(*PROFILE_LIST, LESHY) if (observed.get(LESHY.id) or {}).get("encounters",0) else PROFILE_LIST
    for index, profile in enumerate(profiles, 1):
        progress = observed.get(profile.id) or {}
        encounters = progress.get("encounters", 0)
        hunt = (hunts.get(profile.id) or {}) if profile.id in HUNT_IDS else {}
        if not encounters and not hunt.get("encounters", 0):
            entries.append({"id": f"unknown-{index}", "known": False})
            continue
        wins = progress.get("wins", 0)
        won = wins > 0
        guide_at, study_at = (3, 5) if profile.repeatable else (1, 1)
        row = dict(id=profile.id, known=True, title=profile.title,
                   encountered=True, victory=won, encounters=encounters,
                   wins=wins, studied=wins >= study_at, repeatable=profile.repeatable,
                   guideAt=guide_at, studyAt=study_at)
        if profile.id in HUNT_IDS:
            row["hunt"] = hunt_view(profile, hunt)
        if won:
            row["lore"] = profile.lore
        if wins >= guide_at:
            row["guide"] = profile.guide
        if won and profile.trophy:
            row["trophy"] = {**profile.trophy, "owned": profile.trophy["code"] in owned}
        entries.append(row)
    return {"entries": entries}
