from itertools import product
from app.domains.world.navigation_030 import (
    DEFAULT_IZBA_NAVMESH as hut, DEFAULT_CELLAR_1_NAVMESH as cellar,
    FLOOR_TRANSITIONS,
)


def test_furniture_and_thresholds():
    assert hut.is_point_walkable((290, 735))
    assert not hut.is_point_walkable((261, 666))
    assert not hut.is_point_walkable((367, 650))
    assert not hut.segment_clear((320, 645), (425, 645))
    assert hut.find_path((320, 645), (425, 645))
    for x in range(180, 231, 10):
        assert not hut.is_point_walkable((x, x+620))
    for (room, _), transition in FLOOR_TRANSITIONS.items():
        assert (hut if room == "izba" else cellar).is_point_walkable(transition.stand_point)


def test_all_routes_and_recovery_grid():
    for mesh in (hut, cellar):
        for a,b in mesh.edges:
            assert mesh.segment_clear(mesh.waypoints[a],mesh.waypoints[b])
        for start,end in product(mesh.waypoints.values(), repeat=2):
            path = mesh.find_path(start,end)
            assert path and path[0] == start and path[-1] == end
            assert all(mesh.segment_clear(a,b) for a,b in zip(path,path[1:]))
        points = [(x,y) for x in range(90,501,10) for y in range(600,901,10)
                  if mesh.is_point_walkable((x,y))]
        assert len(points) == (634 if mesh is hut else 353)
        for start in points:
            assert mesh.find_path(start,next(iter(mesh.waypoints.values()))), start


def test_plinth_and_chest_clearance():
    for pt in ((177, 618), (150, 610), (180, 649), (210, 664), (307, 670)):
        assert not hut.is_point_walkable(pt)
    for pt in ((185, 765), (285, 735), (165, 675)):
        assert hut.is_point_walkable(pt)
        assert hut.find_path(pt, hut.waypoints["wp_chest"])
    assert not hut.segment_clear((165, 675), (321, 690))
