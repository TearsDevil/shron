"""Bounded experimental modifiers; author reference remains neutral."""
from app.domains.world import attributes203,curse202,fate199
from app.core.config import settings

def derive(char):
 points={name:attributes203.excess(char,name) for name in fate199.STATS}
 curse=curse202.active_codes(char)
 mods={"attack":min(2,points["strength"]//6),"block":min(2,points["dexterity"]//6),
       "spell":min(2,points["intellect"]//6),"will":min(2,points["will"]//6),
       "parley":min(2,points["charisma"]//6),"cold":int("cold_blood" in curse),
       "rust":int("rust_breath" in curse)}
 secret=settings.fate201_secret
 if secret and len(secret)>=16:mods["luck"]=max(-1,min(1,fate199.sealed_luck(secret.encode(),char.id)))
 power=max(1,3-int(char.stamina<=25)-int("ash_thirst" in curse))
 max_hp=max(1, min(62+min(6,points["endurance"]//3),char.hp))
 conditions=[]
 if char.stamina<=25:conditions.append("Силы истощены.")
 if "ash_thirst" in curse:conditions.append("Зольная жажда иссушает силы.")
 if "cold_blood" in curse:conditions.append("Раны переносятся тяжелее.")
 if "dead_grip" in curse:conditions.append("Кисть не держит оружие.")
 if "rust_breath" in curse:conditions.append("Оружие изнашивается быстрее.")
 return {"mods":mods,"power":power,"max_hp":max_hp},conditions
