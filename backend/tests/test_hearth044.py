from app.domains.hut.hearth import COST, BURN, EMBERS, LIMIT, change, public, warmth
from app.domains.world.navigation_030 import DEFAULT_IZBA_NAVMESH, DEFAULT_CELLAR_1_NAVMESH


def test_cycle():
    flags, stock = {}, {"dry_branch": LIMIT*COST+1}
    for i in range(LIMIT):
        now = (i+1)*BURN
        assert public(flags, now)["state"] == "cold"
        change(flags, stock, "fuel", now)
        assert public(flags, now)["state"] == "prepared"
        change(flags, stock, "ignite", now)
        assert public(flags, now)["state"] == "burning"
        assert public(flags, now+BURN-EMBERS)["state"] == "dying"
        assert warmth(flags, {"rest": now-100}, now+100) == 20
        assert warmth(flags, {"rest": now+BURN}, now+BURN+200) == 0
    assert public(flags, now+BURN)["state"] == "damaged"
    change(flags, stock, "mend_stove", now+BURN)
    assert public(flags, now+BURN)["state"] == "cold"
    assert stock["dry_branch"] == 0
    for action in ("fuel", "ignite", "mend_stove"):
        try:
            change(flags, stock, action, now+BURN)
        except ValueError:
            continue
        raise AssertionError(action)


def test_approaches():
    for nav in (DEFAULT_IZBA_NAVMESH, DEFAULT_CELLAR_1_NAVMESH):
        for a in nav.waypoints.values():
            for b in nav.waypoints.values():
                path = nav.find_path(a,b)
                assert path and all(nav.segment_clear(x,y) for x,y in zip(path,path[1:]))
    hut = DEFAULT_IZBA_NAVMESH
    path = hut.find_path((185,765), (385,620))
    assert path and len(path) >= 3 and not hut.segment_clear(path[0],path[-1])
    for point in ((260,645),(350,660),(100,735),(300,310)):
        assert not DEFAULT_IZBA_NAVMESH.is_point_walkable(point)
