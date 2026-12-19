"""Player-private observations, recorded only by live combat commands."""
from dataclasses import dataclass

from app.domains.combat import enemies_063, gatekeeper_063, ridge_067
from app.domains.world import mire063, ridge067


@dataclass(frozen=True)
class Profile:
    id: str
    title: str
    lore: str
    guide: str
    trophy: dict[str, str] | None = None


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
            "Удар требует сил. Возьми исправное оружие или отступи, пока не иссякли силы."),
    *(Profile(key, enemies_063.PROFILES[key]["name"], lore, enemies_063.PROFILES[key]["note"])
      for key, lore in _mire.items()),
    Profile(mire063.BOSS, gatekeeper_063.NAME, "Смотритель старой гати не покинул переправу.",
            "Береги силы для замахов. Не бей тяжёлым ударом в выставленный щит.", mire063.TROPHY),
    *(Profile(key, ridge_067.PROFILES[key][0], lore, guide,
              ridge067.TROPHY if key == ridge_067.BOSS else None)
      for key, (lore, guide) in _ridge.items()),
)
PROFILES = {profile.id: profile for profile in PROFILE_LIST}
assert set(_mire) == set(mire063.VICTORY_LOOT)
assert set(_ridge) == set(ridge_067.PROFILES)


def observe(character, profile_id: str, *, won: bool = False) -> None:
    """Called under the authoritative character row lock, before combat commit."""
    if profile_id not in PROFILES:
        return
    old = character.bestiary084 or {}
    previous = old.get(profile_id) or {}
    value = {"encountered": True, "victory": won or previous.get("victory") is True}
    if value != previous:
        character.bestiary084 = {**old, profile_id: value}


def view(observations: dict | None, owned: set[str]) -> dict:
    entries = []
    observed = observations or {}
    # Numeric slots are not game IDs and expose no unrevealed enemy metadata.
    for index, profile in enumerate(PROFILE_LIST, 1):
        progress = observed.get(profile.id) or {}
        if progress.get("encountered") is not True:
            entries.append({"id": f"unknown-{index}", "known": False})
            continue
        won = progress.get("victory") is True
        row = dict(id=profile.id, known=True, title=profile.title, lore=profile.lore,
                   guide=profile.guide, encountered=True, victory=won)
        if won and profile.trophy:
            row["trophy"] = {**profile.trophy, "owned": profile.trophy["code"] in owned}
        entries.append(row)
    return {"entries": entries}
