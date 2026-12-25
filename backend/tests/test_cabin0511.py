from itertools import product
from app.domains.world.navigation_030 import (
    DEFAULT_IZBA_NAVMESH as hut, DEFAULT_CELLAR_1_NAVMESH as cellar,
    DEFAULT_BUTCHERY_2_NAVMESH as butchery, DEFAULT_SMELTERY_3_NAVMESH as smeltery, DEFAULT_HERBALIST_4_NAVMESH as herbalist, DEFAULT_SANCTUM_5_NAVMESH as sanctum, FLOOR_TRANSITIONS,
)


def test_furniture_and_thresholds():
    assert hut.is_point_walkable((290, 735))
    assert not hut.is_point_walkable((261, 666))
    assert not hut.is_point_walkable((367, 650))
    assert not hut.segment_clear((320, 645), (425, 645))
    assert hut.find_path((320, 645), (425, 645))
    for x in range(180, 231, 10):
        assert not hut.is_point_walkable((x, x+620))
    meshes = {mesh.room_id: mesh for mesh in (hut, cellar, butchery, smeltery, herbalist, sanctum)}
    for (room, _), transition in FLOOR_TRANSITIONS.items():
        assert meshes[room].is_point_walkable(transition.stand_point)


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


def test_shared_cabin_corner_clearance_and_saved_positions():
    from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH as shared

    assert shared.is_point_walkable((261, 666))  # old centre chest is gone
    assert shared.is_point_walkable((260, 622))  # old log pile and chest contact no longer block the aisle
    assert shared.is_point_walkable((329, 637))
    for point in [(190, 620), (213, 612), (215, 624), (243, 612), (329, 613), (160, 815)]:
        assert not shared.is_point_walkable(point)
    assert shared.is_point_walkable((406, 641))  # no invisible elder in the eastern aisle
    assert not shared.is_point_walkable((61, 673))  # real elder stays by the logs
    approach=shared.waypoints["wp_stove"]
    assert approach[1]>628 and shared.is_point_walkable(approach)
    assert shared.find_path(approach,(215,624)) is None
    assert hut.waypoints["wp_stove"] == (165., 675.)
    assert hut.waypoints["wp_chest"] == (247., 723.)
    assert not shared.segment_clear((180, 630), (260, 622))
    for a,b in shared.edges:
        assert shared.segment_clear(shared.waypoints[a], shared.waypoints[b]), (a,b)
    for start,end in product(shared.waypoints.values(), repeat=2):
        path = shared.find_path(start,end)
        assert path and path[0] == start and path[-1] == end
        assert all(shared.segment_clear(a,b) for a,b in zip(path,path[1:]))
    for x,y in product(range(90,501,10),range(600,901,10)):
        if shared.is_point_walkable((x,y)):
            assert shared.find_path((x,y),shared.waypoints["wp_aisle"]), (x,y)
