"""Same-night reconciliation, not synthetic historical wave awards."""
from datetime import datetime, timezone
from unittest.mock import AsyncMock
import pytest
from app.scheduler import msk_cycle as cycle
from app.core.config import settings
from app.models.game import HutPhase


@pytest.mark.parametrize(("hour", "minute", "due"), [
    (0, 0, []), (2, 59, []), (3, 0, [3]), (12, 59, [3]),
    (13, 0, [3, 13]), (21, 0, [3, 13, 21]), (23, 59, [3, 13, 21]),
])
def test_elapsed_hours_msk(hour, minute, due):
    now = datetime(2026, 12, 27, hour, minute, tzinfo=cycle.MSK_TZ)
    assert cycle.elapsed_wave_hours(now.astimezone(timezone.utc), (21, 3, 13, 3)) == due


@pytest.mark.asyncio
async def test_reconcile_only_elapsed_current_night(monkeypatch):
    class Clock:
        @classmethod
        def now(cls, tz):
            return datetime(2026, 12, 27, 14, 5, tzinfo=tz)
    monkeypatch.setattr(cycle, "datetime", Clock)
    monkeypatch.setattr(settings, "enable_siege226", True)
    switch = AsyncMock()
    process = AsyncMock()
    monkeypatch.setattr(cycle, "process_midnight_phase_switch", switch)
    monkeypatch.setattr(cycle, "process_siege_wave", process)
    monkeypatch.setattr(cycle, "compute_msk_cycle", lambda: (HutPhase.NIGHT, 35, ""))
    await cycle.reconcile_current_night()
    assert [call.args for call in process.await_args_list] == [(3,), (13,)]
    assert all(call.kwargs == {"notify":False, "expected_day":35} for call in process.await_args_list)
    switch.assert_awaited_once_with(notify=False, stale_only=True)


@pytest.mark.asyncio
async def test_day_or_disabled_reconcile_never_fabricates_wave(monkeypatch):
    monkeypatch.setattr(settings, "enable_siege226", True)
    switch = AsyncMock()
    process = AsyncMock()
    monkeypatch.setattr(cycle,"process_midnight_phase_switch",switch)
    monkeypatch.setattr(cycle,"process_siege_wave",process)
    monkeypatch.setattr(cycle,"compute_msk_cycle",lambda: (HutPhase.DAY, 36, ""))
    await cycle.reconcile_current_night()
    switch.assert_awaited_once()
    process.assert_not_awaited()
    monkeypatch.setattr(settings, "enable_siege226", False)
    await cycle.reconcile_current_night()
    assert switch.await_count == 1
    process.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(("phase", "day", "wave"), [(HutPhase.DAY,36,3), (HutPhase.NIGHT,36,3), (HutPhase.NIGHT,35,21)])
async def test_stale_day_or_future_wave_rejected_before_db(monkeypatch, phase, day, wave):
    class Clock:
        @classmethod
        def now(cls,tz):
            return datetime(2026,12,27,14,5,tzinfo=tz)
    monkeypatch.setattr(cycle, "datetime", Clock)
    monkeypatch.setattr(settings,"enable_siege226",True)
    monkeypatch.setattr(cycle, "compute_msk_cycle", lambda: (phase,day,""))
    monkeypatch.setattr(cycle, "process_midnight_phase_switch", AsyncMock())
    def forbidden():
        raise AssertionError("No DB access for stale/future wave")
    monkeypatch.setattr(cycle, "AsyncSessionLocal", forbidden)
    await cycle.process_siege_wave(wave, notify=False, expected_day=35)


@pytest.mark.asyncio
async def test_elapsed_reconcile_uses_query_receipt_and_day_fence(monkeypatch):
    class Clock:
        @classmethod
        def now(cls,tz):
            return datetime(2026,12,27,14,5,tzinfo=tz)
    class Rows:
        def all(self):
            return ["hut-id"]
    class Session:
        async def __aenter__(self):
            return self
        async def __aexit__(self,*args):
            pass
        async def scalars(self,query):
            sql=str(query)
            params=query.compile().params
            assert "resolved_waves" in params.values()
            assert "3" in params.values()
            assert 35 in params.values()
            assert "IS NULL" in sql
            return Rows()
    monkeypatch.setattr(cycle,"datetime",Clock)
    monkeypatch.setattr(settings,"enable_siege226",True)
    monkeypatch.setattr(cycle,"compute_msk_cycle",lambda: (HutPhase.NIGHT,35,""))
    monkeypatch.setattr(cycle,"process_midnight_phase_switch",AsyncMock())
    monkeypatch.setattr(cycle,"AsyncSessionLocal",Session)
    resolve=AsyncMock(return_value={"skipped":True})
    notify=AsyncMock()
    monkeypatch.setattr(cycle,"resolve_siege_wave_for_hut",resolve)
    monkeypatch.setattr(cycle,"notify_hut_players",notify)
    await cycle.process_siege_wave(3,notify=True,expected_day=35)
    assert resolve.await_args.args[1:]==("hut-id",3)
    assert resolve.await_args.kwargs=={"expected_day":35}
    notify.assert_not_awaited()

# Native database test: process real scheduled waves, not merely call a fake
# resolver. Only the wall-clock and isolated fixture's character are synthetic.
from .test_package5_integration import test_client, fresh_hut_per_test
from .test_mire060 import make_hero

@pytest.mark.asyncio
async def test_native_reconcile_two_due_slots_once_and_leave_expired_slot_missing(test_client,fresh_hut_per_test,monkeypatch):
    import copy
    from app.domains.hut import service
    from app.models.game import Character,Hut
    client,sessions=test_client
    monkeypatch.setattr(settings,"enable_siege226",True)
    monkeypatch.setattr(settings,"app_env","development")
    phase=[HutPhase.DAY,35,""]
    class Clock:
        @classmethod
        def now(cls,tz):
            return datetime(2026,12,27,14,5,tzinfo=tz)
    monkeypatch.setattr(cycle,"datetime",Clock)
    monkeypatch.setattr(cycle,"compute_msk_cycle",lambda:tuple(phase))
    monkeypatch.setattr(service,"compute_msk_cycle",lambda:tuple(phase))
    actor,headers=await make_hero(client,sessions)
    async with sessions() as db:
        char=await db.get(Character,actor)
        hid=char.hut_id
        house=await db.get(Hut,hid)
        house.phase=HutPhase.DAY
        house.day_number=35
        house.world_flags={}
        # One backwards-clock fixture and this test's actor share the
        # actual scheduler query. Prior test actors are kept independent.
        future=Hut(name="QA future clock",phase=HutPhase.NIGHT,day_number=120,season_chapter=1,
            door_hp=100,door_max_hp=250,tunnel_level=1,shared_storage={},peddler_stock={},
            world_flags={"night226":{"day":122}})
        ledger_ahead=Hut(name="QA future ledger",phase=HutPhase.DAY,day_number=35,season_chapter=1,
            door_hp=100,door_max_hp=250,tunnel_level=1,shared_storage={},peddler_stock={},
            world_flags={"night226":{"day":122}})
        db.add_all([future,ledger_ahead]);await db.flush();future_id=future.id;ledger_id=ledger_ahead.id
        await db.commit()
    class ScopedSession:
        async def __aenter__(self):
            self.cm=sessions()
            self.real=await self.cm.__aenter__()
            return self
        async def __aexit__(self,*args):
            await self.cm.__aexit__(*args)
        async def scalars(self,query):
            return await self.real.scalars(query.where(Hut.id.in_([hid,future_id,ledger_id])))
        def __getattr__(self,name):
            return getattr(self.real,name)
    monkeypatch.setattr(cycle,"AsyncSessionLocal",ScopedSession)
    order=await client.post("/night/duty",headers=headers,json={"day":35,"revision":0,"duty":"DOOR_TRAPS"})
    assert order.status_code==200,order.text
    phase[0]=HutPhase.NIGHT
    await cycle.reconcile_current_night()
    async def read():
        async with sessions() as db:
            house=await db.get(Hut,hid)
            return copy.deepcopy(house.world_flags),house.door_hp
    accepted,door=await read()
    assert set(accepted["night226"]["waves"])=={"3","13"}
    assert accepted["resolved_waves"]=={"3":35,"13":35}
    await cycle.reconcile_current_night()
    assert await read()==(accepted,door)
    phase[:]=[HutPhase.DAY,36,""]
    await cycle.reconcile_current_night()
    archived,_=await read()
    assert archived["night226"]["last"]["missingHours"]==[21]
    assert set(archived["night226"]["last"]["waves"][i]["hour"] for i in range(2))=={3,13}
    async with sessions() as db:
        future=await db.get(Hut,future_id)
        assert future.day_number==120 and future.world_flags=={"night226":{"day":122}}
        assert future.phase==HutPhase.NIGHT and future.door_hp==100
        ledger_ahead=await db.get(Hut,ledger_id)
        assert ledger_ahead.day_number==35 and ledger_ahead.world_flags=={"night226":{"day":122}}
        assert ledger_ahead.phase==HutPhase.DAY and ledger_ahead.door_hp==100


def test_phase_guard_preserves_future_ledger_and_same_day_night():
    from types import SimpleNamespace
    hut=SimpleNamespace(day_number=35,phase=HutPhase.NIGHT,world_flags={"night226":{"day":36}})
    assert not cycle.phase_may_advance(hut,HutPhase.DAY,35)
    assert not cycle.phase_may_advance(hut,HutPhase.NIGHT,35)
    hut.world_flags={"night226":{"day":35}}
    assert not cycle.phase_may_advance(hut,HutPhase.DAY,35)
    assert cycle.phase_may_advance(hut,HutPhase.NIGHT,35)
    assert cycle.phase_may_advance(hut,HutPhase.DAY,36)
    hut.day_number=36
    assert not cycle.phase_may_advance(hut,HutPhase.NIGHT,35)

@pytest.mark.asyncio
async def test_native_snapshot_and_relogin_preserve_committed_night_during_clock_rollback(test_client,fresh_hut_per_test,monkeypatch):
    import copy
    from app.domains.hut import service,siege226
    from app.models.game import Character,Hut,User
    client,sessions=test_client
    monkeypatch.setattr(settings,"enable_siege226",True)
    monkeypatch.setattr(settings,"app_env","development")
    actual=[HutPhase.DAY,51,""]
    monkeypatch.setattr(service,"compute_msk_cycle",lambda:tuple(actual))
    actor,headers=await make_hero(client,sessions)
    async with sessions() as db:
        char=await db.get(Character,actor)
        user=await db.get(User,char.user_id)
        tg=user.tg_id
        hid=char.hut_id
        house=await db.get(Hut,hid)
        house.phase=HutPhase.NIGHT;house.day_number=51
        book=siege226.fresh(51)
        book["members"][str(actor)]={"name":char.name,"role":"DOOR_TRAPS","given":0,"fuel":0,"repair":0,"spent":{}}
        house.world_flags={siege226.KEY:book,"raid_ready":{"sentinel":51},"resolved_waves":{"3":51}}
        house.peddler_stock={}
        await db.commit()
        before=(house.phase,house.day_number,copy.deepcopy(house.world_flags),house.peddler_stock,house.door_hp)
        assert not service.synchronize_hut_phase(house)
        assert (house.phase,house.day_number,house.world_flags,house.peddler_stock,house.door_hp)==before
    for rollback_day in (51,50):
        actual[:]=[HutPhase.DAY,rollback_day,""]
        res=await client.get("/hut/snapshot",headers=headers)
        assert res.status_code==200,res.text
        state=res.json()["hut"]
        assert state["phase"]=="NIGHT" and state["day_number"]==51
        watch=state["night226"]
        assert watch["clockPaused"] and watch["role"]=="DOOR_TRAPS"
        assert watch["nextWave"] is None and not watch["canPrepare"]
        login=await client.post("/auth/telegram",json={"dev_tg_id":tg})
        assert login.status_code==200,login.text
        assert login.json()["snapshot"]["hut"]["night226"]["clockPaused"]
        assert login.json()["snapshot"]["me"]["id"]==str(actor)
        async with sessions() as db:
            house=await db.get(Hut,hid)
            assert (house.phase,house.day_number,house.world_flags,house.peddler_stock,house.door_hp)==before
    # Resume at the actual persisted night; no destructive normalization or
    # artificial skipped morning.
    actual[:]=[HutPhase.NIGHT,51,""]
    res=await client.get("/hut/snapshot",headers=headers)
    assert res.status_code==200,res.text
    watch=res.json()["hut"]["night226"]
    assert not watch["clockPaused"] and watch["canPrepare"]
    assert watch["role"]=="DOOR_TRAPS" and watch["nextWave"] is not None
