"""Curated SHR-CONTENT-155 atmosphere, never a source of game actions or loot.

Adapted text only: display names, time, cause and epitaph are separate trusted
snapshot fields. No Drive payloads, invented prior acquaintance or effects.
"""
from zlib import crc32


# Source ID, period(s), weather(s), inclusive age band, optional confirmed foe,
# adapted scene. Weather constraints describe current game conditions, not death.
MIRE = (
    ("RM_01", (), ("fog",), (0, 23), "", "В тумане у гнилых мостков из чёрной воды тянутся белёсые пузыри. У самого настила видны останки."),
    ("RM_02", ("night",), (), (0, 71), "", "В ночном сумраке проступает замшелая кочка. У кривой ольхи виднеются останки; в чёрной воде не отражается ничего."),
    ("RM_03", (), ("rain", "storm"), (0, 11), "", "Дождь сбивает бурую пену у коряги. Трава вокруг останков ещё примята, ил не успел её скрыть."),
    ("RM_04", ("day",), ("clear", "fog"), (24, 71), "", "Над заросшим окном топи роится мошкара. Останки у воды уже затянуло рыжей тиной."),
    ("RM_07", ("night",), ("fog",), (0, 23), "шишиг", "Из-под воды тускло блестит стекло разбитого фонаря. Останки лежат рядом; сырой мох расцарапан когтями."),
    ("RM_08", ("day",), ("rain",), (48, 71), "", "Останки почти скрыла чёрная жижа. Краешек сумки ещё виден над водой."),
    ("RM_09", (), ("wind",), (0, 71), "", "Ветер пригибает рыжий осот. За кочкой открывается то, что скрывала трава."),
    ("RM_10", ("dawn",), ("fog",), (6, 36), "болотник", "Утренний туман стелется по гати. На скользких брёвнах видны останки, чуть дальше в мху темнеют борозды."),
    ("RM_11", (), (), (0, 71), "", "Две кривые болотные берёзы сплелись корнями над узкой протокой. В тёмном кармане под корнями лежат останки."),
    ("RM_12", ("dusk", "night"), ("rain",), (0, 48), "", "С мокрой ивы срываются две вороны. Под деревом у самой кромки трясины лежат останки."),
    ("RM_14", (), (), (0, 11), "", "Вода в отпечатках сапог ещё мутная. Останки лежат у поваленного ствола."),
    ("RM_15", ("night",), ("clear",), (24, 71), "", "Звёзды отражаются в чёрном омуте. На берегу тихо, у кромки воды видны останки."),
)
RIDGE = (
    ("DR_01", ("day",), ("wind",), (0, 71), "", "Сухой ветер свистит в трещинах известняка. У самого края уступа видны останки."),
    ("DR_02", ("dusk",), ("wind",), (0, 48), "звонар", "В сумерках Сухого Кряжа даже тишина звенит, как треснувшая медь. Останки припорошены пылью."),
    ("DR_04", ("day",), ("clear",), (0, 23), "", "Свежие царапины на белом камне ведут к неглубокой расщелине. Среди обломков сланца видны останки."),
    ("DR_05", ("dawn",), (), (0, 71), "", "Первый свет золотит колючие кусты. В их тени лежат останки."),
    ("DR_06", (), ("wind", "fog"), (24, 71), "", "Из щели между плоскими камнями выглядывает край потемневшей ткани. Под камнями видны останки."),
    ("DR_09", (), (), (48, 71), "", "Ветра Сухого Кряжа не знают пощады. Среди камней ещё можно разглядеть потрёпанные ремни и останки."),
    ("DR_10", ("dusk",), ("clear",), (0, 36), "", "Закат окрашивает скалы в цвет ржавого железа. Посреди каменистого плато заметны останки."),
    ("DR_11", (), ("wind", "rain"), (0, 71), "", "Известняковая плита образует неглубокий навес. Под нею, в тени, видны останки."),
    ("DR_14", ("night",), ("wind",), (0, 71), "", "На развилке ветер налетает с двух сторон. У межевого столба лежат останки."),
)
UNIVERSAL = (
    ("UN_02", (), (), (24, 71), "", "В стороне от натоптанной дороги лежат останки. Время и непогода успели замести следы."),
    ("UN_03", ("night",), (), (0, 71), "", "В ночном полумраке легко принять этот холмик за корягу. Подойдя ближе, замечаешь останки."),
    ("UN_04", (), ("rain",), (0, 71), "", "Струи воды стекают по мокрой одежде. Никому не хочется лежать под таким небом."),
    ("UN_05", ("dawn", "dusk"), ("fog",), (0, 71), "", "Туман расступается всего на несколько шагов, открывая останки. Словно сама земля спрятала их от лишних глаз."),
    ("UN_08", (), (), (48, 71), "", "Останки почти сравнялись с землёй. С тропы их уже трудно разглядеть."),
    ("UN_09", ("day",), ("clear",), (0, 71), "", "День выдался на удивление тихим. Оттого останки кажутся особенно чужеродными на этой земле."),
    ("UN_10", (), (), (0, 71), "", "Кто-то шёл той же дорогой, что и ты. У обочины она для кого-то оборвалась."),
)
# Rare observations adapted from RARE_04/05/06/07/10/11/12. Descriptions only.
RARE = (
    ("04", "", "", "Стоит наклониться к останкам, как позади сухо хрустит ветка. Оборачиваешься: никого."),
    ("05", "ridge", "wind", "Ветер приносит едва слышный надтреснутый звон. Звук стихает, стоит прислушаться."),
    ("06", "", "wind", "На миг кажется, что ветер произносит имя. Но слышен лишь скрип сухостоя."),
    ("07", "mire", "", "За спиной дважды чавкает грязь. Поворачиваешься: только круги расходятся по луже."),
    ("10", "", "", "На камне рядом выведено углём: «БЕГИ». Почерк обрывается на последней букве."),
    ("11", "", "", "Воздух над останками заметно холоднее. Изо рта вдруг вырывается белёсый пар."),
    ("12", "", "", "Над останками будто вспыхивает тусклая синяя искра. Моргаешь: ничего."),
)
# HERO_DISC_06/07/11/13/15, HERO_LOOT_02/04/06/07/09/11/15,
# HERO_EMPTY_02/06/07/09. Adjust references to actual materials and pronouns.
DISC = ("Земля тут гостеприимная: никого не отпускает.", "Зато больше не зябнет.",
        "Обычная дорога. Обычный конец.", "Навь забрала своё, а нам смотреть.",
        "Ладно. Лучше не задерживаться.")
CLAIM = ("Не со зла беру. Рядом бы не лечь.", "Пусть послужит ещё разок.",
         "В хозяйстве сгодится, как ни крути.", "Не грабёж, а спасение имущества.",
         "Обещаю, не буду тратить попусту.", "Живым нужнее. Навь не спорит.",
         "Скромное наследство, да всё ж не пустое.")
EMPTY = ("Только ветер да старые ремни.", "Зря только руки испачкала.",
         "Навь нынче жадная: всё себе.", "Ничего. По крайней мере, не тяжело.")


def _word_gender(gender):
    gender = str(getattr(gender, "value", gender)).lower()
    return "f" if gender in ("female", "f") else "m" if gender in ("male", "m") else ""


def _slot(salt, channel, size):
    # Stable presentation across reloads; not used to select a corpse or reward.
    return crc32(f"{channel}:{salt}".encode()) % size


def _region(region):
    region = str(region or "").lower().replace("_", " ")
    if region in ("mire", "mire063", "mire:story", "trail:rotting marsh", "road:reg 045 rotten mire", "rotting marsh", "reg 045 rotten mire", "гнилая топь"):
        return "mire"
    if region in ("ridge", "ridge067", "ridge:story", "dry ridge", "сухой кряж"):
        return "ridge"
    return ""


def _pool(rows, air, period, cause, age):
    matches = []
    for row in rows:
        _, parts, weathers, (lo, hi), foe, _ = row
        if ((not parts or period in parts) and (not weathers or air in weathers)
                and lo <= age <= hi and (not foe or foe in cause)):
            # Exact cause overrides mere scenery; otherwise favor weather/period.
            matches.append((3 * bool(foe) + bool(parts) + bool(weathers), row))
    best = max((weight for weight, _ in matches), default=-1)
    return [row for weight, row in matches if weight == best]


def narration(*, salt: str, region: str, weather: str, period: str, cause: str,
              age_hours: int, viewer_gender: str, deceased_gender: str, status: str) -> dict:
    """Return prose for a server-verified, already selected encounter."""
    where = _region(region)
    age = max(0, min(age_hours, 71))
    found = _word_gender(deceased_gender)
    viewer = _word_gender(viewer_gender)

    def action(m, f, neutral):
        return {"m": m, "f": f}.get(viewer, neutral)

    if status == "offered":
        rows = _pool(MIRE if where == "mire" else RIDGE if where == "ridge" else (),
                     weather, period, str(cause or "").lower(), age)
        rows = rows or _pool(UNIVERSAL, weather, period, str(cause or "").lower(), age)
        description = rows[_slot(salt, "scene", len(rows))][-1]
        rare = [line for _, r, w, line in RARE
                if (not r or r == where) and (not w or w == weather)]
        detail = rare[_slot(salt, "rare-line", len(rare))] if _slot(salt, "rare", 100) < 8 else (
            DISC[_slot(salt, "find-line", len(DISC))] if _slot(salt, "quip", 100) < 14 else None)
        subject = {"f": "останки путницы", "m": "останки путника"}.get(found, "чужие останки")
        # Adapted CHRON_01/02/03; no exact coordinates in the personal record.
        chronicle = action(f"Обнаружил {subject} на тропе.", f"Обнаружила {subject} на тропе.",
                           f"На тропе обнаружены {subject}.")
    elif status == "claimed":
        # INT_LOOT, CHRON_06 adapted without a presumed item name.
        description = "Ты забираешь то, что ещё пригодится живым."
        detail = CLAIM[_slot(salt, "loot-line", len(CLAIM))]
        chronicle = action("Забрал уцелевшие припасы с останков.", "Забрала уцелевшие припасы с останков.",
                           "Уцелевшие припасы с останков теперь в рюкзаке.")
    elif status == "passed":
        # INT_PASS_BY, CHRON_24.
        description = "Ты отводишь взгляд и продолжаешь путь. Чужая смерть — плохой спутник на долгой дороге."
        detail = None
        chronicle = action("Увидел останки, но прошёл мимо.", "Увидела останки, но прошла мимо.",
                           "Останки остались нетронутыми.")
    elif status == "empty":
        # INT_LOOT empty outcome, CHRON_25.
        description = "В сумах пусто: либо кто-то успел раньше, либо и брать-то было нечего."
        detail = EMPTY[_slot(salt, "empty-line", len(EMPTY))]
        if detail == EMPTY[1]:
            detail = action("Зря только руки испачкал.", detail, "Зря только руки в грязи.")
        chronicle = action("Осмотрел останки, но ничего не нашёл.", "Осмотрела останки, но ничего не нашла.",
                           "В сумах ничего не нашлось.")
    elif status == "full":
        return {"description": "В рюкзаке нет места. Вещи остаются при останках.", "chronicle": ""}
    else:
        return {"description": "От останков на тропе не осталось и следа.", "chronicle": ""}
    return {"description": description, "chronicle": chronicle, **({"detail": detail} if detail else {})}
