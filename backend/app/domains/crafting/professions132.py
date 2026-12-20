"""Optional professional techniques backed by existing skill XP and thresholds."""
import json

from app.core.config import settings
from . import mastery

CATALOG = json.loads((settings.game_data_dir / "professions_132.json").read_text(encoding="utf-8"))
BY_TRACE = {row["scene"]: job for job, row in CATALOG.items()}
FIELD_XP = 2
PRACTICE_XP = 4
FIELD_RANK = 2
RECIPE_RANK = 3

LEVELS = (
    ("Ученик", "Ремесло и полевые находки дают опыт. Ранг 2 открывает свой приём и разговор."),
    ("Подмастерье", "Открыты профессиональный приём и разговор. На ранге 3 доступен учебный рецепт."),
    ("Умелец", "Открыты профессиональный приём, разговор и учебный рецепт."),
)


def rank(char, job):
    return mastery.level(mastery.experience(char, job))


def progress(char):
    rows = []
    for job, name in mastery.rules["names"].items():
        xp = max(0, min(mastery.thresholds[-1], mastery.experience(char, job)))
        current = mastery.level(xp)
        stage, benefit = LEVELS[min(current - 1, len(LEVELS) - 1)]
        rows.append(dict(id=job, name=name, xp=xp, rank=current, stage=stage, benefit=benefit,
                         base=mastery.thresholds[current - 1],
                         target=mastery.thresholds[current] if current < len(mastery.thresholds) else None))
    return rows


def field_job(edge, stage):
    return BY_TRACE.get(stage["id"]) if edge.get("mastery132") else None


def technique(char, edge, stage):
    job = field_job(edge, stage)
    return CATALOG[job] if job and rank(char, job) >= FIELD_RANK else None


def topics(char, resident):
    return [dict(id=job, name=mastery.rules["names"][job], topic=row["topic"], text=row["dialogue"])
            for job, row in CATALOG.items()
            if row["resident"] == resident and rank(char, job) >= FIELD_RANK]


def recipes(reference):
    rows = {}
    for job, row in CATALOG.items():
        spec = row["recipe"]
        original = reference[spec["reference"]]
        costs = dict(original["cost"])
        extra = spec["extra"]
        costs[extra] = costs.get(extra, 0) + 1
        rows["practice132_" + job] = dict(name=spec["name"], out=original["out"], cost=costs, profession132=job)
    return rows
