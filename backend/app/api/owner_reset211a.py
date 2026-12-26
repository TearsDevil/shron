"""Public 0.8.46 owner reset routes intentionally unavailable in 0.9.0.

Keep the endpoint surface so an older UI safely hides the action. The prior
archive generation remains enforced by native Telegram authentication. No
reset implementation is callable in a schema with Fate/custody ledgers.
"""
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel

router=APIRouter(prefix="/owner-reset",tags=["owner-reset"])

class Confirmation(BaseModel):
    token:str
    confirmationText:str

@router.get("/status")
async def reset_status():
    raise HTTPException(404,"Недоступно")

@router.post("/prepare")
async def prepare():
    raise HTTPException(404,"Недоступно")

@router.post("/confirm")
async def confirm(body:Confirmation):
    raise HTTPException(404,"Недоступно")
