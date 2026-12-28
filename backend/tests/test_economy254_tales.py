"""Old claim ledger, with exact prior prize already absent from inventory."""
from copy import deepcopy
import pytest
from app.domains.world import fate201 as f,tale_discovery215 as d
from app.models.game import Character,CharacterStatus
from .test_story_rewards252 import flags
from .test_fate203_recovery_transport import state,actor,call,choose,local_recovery

@pytest.mark.asyncio
async def test_old_ledger_anchors_spent_prize(local_recovery):
    c,ss=local_recovery;cid,h=await actor(c,ss)
    story=f.STORY;claim="find:252_completion:"+story
    async with ss() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,d.KEY:{"version":1,"known":[story]}}
        prior=f.init_run(char,None,{},story)
        prior["stage"]="N12";prior["claims"]=[]
        char.status=CharacterStatus.EXPEDITION
        char.narrative={**char.narrative,"tale251":{story:{"run":"older","seen":["END_SHARED_ESCAPE"],
            "claims":[claim]},f.FERRY:{"claims":["find:foreign"]}}}
        await f.save_state(db,char,{"revision":1,"archives":{}},prior)
        await db.commit()
    before=await state(ss,cid)
    v=await call(c,h,"/v201/tale?story="+story)
    assert await state(ss,cid)==before
    v,b=await choose(c,h,v,"CN12_A")
    assert v["ending"]["id"]=="END_VILLAGE_WITNESS"
    assert not any(x.get("code")=="bast" and x["delta"]>0 for x in v["result"]["changes"])
    proof=await state(ss,cid)
    assert not any(i["template_code"]=="bast" for i in proof["rows"])
    assert await call(c,h,"/v201/tale/choice",b)==v and await state(ss,cid)==proof
    async with ss() as db:
        char=await db.get(Character,cid)
        assert claim in char.narrative["tale251"][story]["claims"]
        assert "find:foreign" not in char.narrative["tale251"][story]["claims"]
