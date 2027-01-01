"""Release A's single scoped entry point; no closed pilot endpoints."""
import secrets
from fastapi import HTTPException
KEY='cardRoad431'
REGION='REG_045_BLACKWOODS'
def gear_pin(items):return sorted([[str(i.id),i.equipped_slot,i.durability] for i in items if i.equipped_slot and i.quantity>0])
def admit(db,char,raw,edge,items,region):
 from . import release560
 return release560.admit(db,char,raw,edge,items,region)
def public(edge,char=None):
 from . import release560,road456
 pin=edge.get(KEY)
 if not release560.valid(pin):return {'blocked':True,'version':'unknown'}
 return road456.public(edge,char)
async def advance(db,char,raw,edge,items,action,region):
 from . import release560,road456
 if not release560.drain(db,edge.get(KEY)):raise HTTPException(409,'Закреплённая встреча недоступна')
 return await road456.advance(db,char,raw,edge,items,action,region)
