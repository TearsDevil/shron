"""Private 0.9 merge: no legacy destructive reset, appearance preserves Fate."""
import os,uuid,time
from copy import deepcopy
import pytest
from sqlalchemy import text
from fastapi import HTTPException
from app.core.config import settings
from app.domains.world import fate200, fate201
from app.domains.combat.appearance_120 import appearance_view211a
from app.models.game import Character, Item, ItemCategory
from app.main import fate_release_readiness,ready
from tests.test_package5_integration import test_client,_build_signed_init_data,fresh_hut_per_test
from ._home_clock229 import fixed_home_clock229,initialized_legacy_home229

@pytest.mark.asyncio
async def test_legacy_repair_respects_active_run_custody_and_curse(test_client,monkeypatch,fresh_hut_per_test,fixed_home_clock229):
    client,sessions=test_client
    owner=uuid.uuid4().int%2**52; bot="100:LOCAL_CANDIDATE"
    for k,v in dict(bot_token=bot, app_env="development", secret_key="local-candidate-reset-test-strong",owner_reset211a_telegram_id=owner,enable_owner_reset211a=True).items(): monkeypatch.setattr(settings,k,v)
    body={"init_data":_build_signed_init_data(owner,"QA",bot)}
    auth=await client.post("/auth/telegram",json=body);assert auth.status_code==200,auth.text
    h={"Authorization":"Bearer "+auth.json()["access_token"]};cid=uuid.UUID(auth.json()["snapshot"]["me"]["id"])
    assert (await client.get("/owner-reset/status",headers=h)).status_code==404
    assert (await client.post("/owner-reset/prepare",json={},headers=h)).status_code==404
    assert (await client.post("/owner-reset/confirm",json={"token":"bad","confirmationText":"НАЧАТЬ ЗАНОВО"},headers=h)).status_code==404
    monkeypatch.setattr(settings,"app_env","production")
    with pytest.raises(HTTPException) as exc:fate_release_readiness()
    assert exc.value.status_code==503
    monkeypatch.setattr(settings,"enable_owner_reset211a",False)
    async with sessions() as db:
        ch=await db.get(Character,cid)
        ch.onboarding_step=5;ch.appearance={"customized":False};ch.narrative={"resident":True,"room":"izba"}
        await db.execute(text("""INSERT INTO shron_fate201_run(character_id,revision,state)
            VALUES(:c,1,'{"story":"ADV_200_WOLFSKINS","stage":"S01"}')"""),{"c":cid})
        await db.commit()
    assert (await client.post("/hut/appearance/resolve",headers=h,json={"preset":"preset_m_hunter_0"})).status_code==409
    async with sessions() as db:
        ch=await db.get(Character,cid)
        await db.execute(text("DELETE FROM shron_fate201_run WHERE character_id=:c"),{"c":cid})
        item=Item(owner_char_id=cid,hut_id=ch.hut_id,template_code="oak_wood",category=ItemCategory.RESOURCE,quantity=2)
        db.add(item);await db.flush();wid=item.id
        await db.execute(text("""INSERT INTO shron_item_custody090(item_id,owner_char_id,hut_id,state,payload)
            VALUES(:i,:c,:h,'held','{"state":"held","code":"oak_wood","quantity": 2}')"""),{"i":wid,"c":cid,"h":ch.hut_id})
        await db.commit()
    assert (await client.post("/hut/appearance/resolve",headers=h,json={"preset":"preset_m_hunter_0"})).status_code==409
    async with sessions() as db:
        ch=await db.get(Character,cid)
        await db.execute(text("""UPDATE shron_item_custody090 SET state='returned',payload=jsonb_set(payload,'{state}','"returned"') WHERE item_id=:i"""),{"i":wid})
        await db.commit()
        state=dict(step=0,now=int(time.time()),curses={},cooldowns={})
        fate200.inflict(state,"mirror_flesh");fate200.inflict(state,"oath_bind");fate201.save_condition_state(ch,state)
        raw=deepcopy(ch.narrative);await db.commit()
        assert appearance_view211a(ch,private=True)["preset"]=="preset_f_scout_0" and ch.appearance=={"customized":False}
    view=await client.get("/hut/snapshot",headers=h);assert view.status_code==200,view.text
    me=view.json()["me"];assert me["gender"]=="FEMALE" and me["appearance"]["preset"]=="preset_f_scout_0" and not me["legacyAppearance211a"]
    assert (await client.post("/hut/appearance/resolve",headers=h,json={"preset":"preset_m_hunter_0"})).status_code==409
    async with sessions() as db:
        ch=await db.get(Character,cid);assert ch.narrative==initialized_legacy_home229(raw,fixed_home_clock229) and ch.appearance=={"customized":False}
        # Synthetic prior public reset archive proves old session invalidation.
        generation=uuid.uuid4()
        await db.execute(text("""INSERT INTO shron_owner_reset211a(id,user_id,character_id,before_state,after_state)
            VALUES(:i,:u,:c,'{}','{}')"""),{"i":generation,"u":ch.user_id,"c":cid})
        await db.commit()
    assert (await client.get("/hut/snapshot",headers=h)).status_code==401
    auth=await client.post("/auth/telegram",json=body);assert auth.status_code==200,auth.text
    assert auth.json()["snapshot"]["me"]["appearance"]["preset"]=="preset_f_scout_0"
