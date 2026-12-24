from __future__ import annotations

import math
from dataclasses import dataclass

Point = tuple[float, float]


def point_in_polygon(pt: Point, poly: list[Point]) -> bool:
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-9) + x1):
            inside = not inside
    return inside


def _on_segment(p: Point, q: Point, r: Point, eps: float = 1e-6) -> bool:
    return (
        min(p[0], r[0]) - eps <= q[0] <= max(p[0], r[0]) + eps
        and min(p[1], r[1]) - eps <= q[1] <= max(p[1], r[1]) + eps
        and abs((q[1] - p[1]) * (r[0] - p[0]) - (q[0] - p[0]) * (r[1] - p[1])) <= eps * 10.0
    )


def segments_intersect(a: Point, b: Point, c: Point, d: Point) -> bool:
    def ccw(p1: Point, p2: Point, p3: Point) -> float:
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) - (p2[1] - p1[1]) * (p3[0] - p1[0])

    d1 = ccw(a, b, c)
    d2 = ccw(a, b, d)
    d3 = ccw(c, d, a)
    d4 = ccw(c, d, b)

    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
        return True

    if abs(d1) <= 1e-6 and _on_segment(a, c, b):
        return True
    if abs(d2) <= 1e-6 and _on_segment(a, d, b):
        return True
    if abs(d3) <= 1e-6 and _on_segment(c, a, d):
        return True
    if abs(d4) <= 1e-6 and _on_segment(c, b, d):
        return True
    return False


@dataclass
class FloorTransition:
    from_room: str
    to_room: str
    required_floor_unlocked: int
    hatch_or_stairs_id: str
    stand_point: Point


@dataclass
class RoomNavMesh:
    room_id: str
    walkable_polygon: list[Point]
    obstacles: list[list[Point]]
    waypoints: dict[str, Point]
    edges: list[tuple[str, str]]

    def is_point_walkable(self, pt: Point) -> bool:
        # segment_clear rejects edge contact, so accepting a point on the
        # boundary would leave a restored player unable to take a first step.
        if not all(math.isfinite(v) for v in pt):
            return False
        for poly in [self.walkable_polygon, *self.obstacles]:
            if any(_on_segment(poly[i-1], pt, vertex) for i, vertex in enumerate(poly)):
                return False
        if not point_in_polygon(pt, self.walkable_polygon):
            return False
        for obs in self.obstacles:
            if point_in_polygon(pt, obs):
                return False
        return True

    def segment_clear(self, a: Point, b: Point) -> bool:
        if not (self.is_point_walkable(a) and self.is_point_walkable(b)):
            return False
        steps = max(4, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 10))
        for s in range(1, steps):
            t = s / steps
            mid = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if not self.is_point_walkable(mid):
                return False
        for poly in [self.walkable_polygon, *self.obstacles]:
            for i in range(len(poly)):
                if segments_intersect(a, b, poly[i], poly[(i + 1) % len(poly)]):
                    return False
        return True

    def find_path(self, start: Point, goal: Point) -> list[Point] | None:
        if not (self.is_point_walkable(start) and self.is_point_walkable(goal)):
            return None
        if self.segment_clear(start, goal):
            return [start, goal]

        nodes: dict[str, Point] = {"__start__": start, "__goal__": goal, **self.waypoints}
        adj: dict[str, list[tuple[str, float]]] = {k: [] for k in nodes}

        for u, v in self.edges:
            if u in nodes and v in nodes and self.segment_clear(nodes[u], nodes[v]):
                w = math.hypot(nodes[u][0] - nodes[v][0], nodes[u][1] - nodes[v][1])
                adj[u].append((v, w))
                adj[v].append((u, w))

        for wp_name, wp_pt in self.waypoints.items():
            if self.segment_clear(start, wp_pt):
                w = math.hypot(start[0] - wp_pt[0], start[1] - wp_pt[1])
                adj["__start__"].append((wp_name, w))
                adj[wp_name].append(("__start__", w))
            if self.segment_clear(wp_pt, goal):
                w = math.hypot(wp_pt[0] - goal[0], wp_pt[1] - goal[1])
                adj[wp_name].append(("__goal__", w))
                adj["__goal__"].append((wp_name, w))

        dist: dict[str, float] = {k: float("inf") for k in nodes}
        prev: dict[str, str | None] = {k: None for k in nodes}
        dist["__start__"] = 0.0
        unvisited = set(nodes.keys())

        while unvisited:
            cur = min(unvisited, key=lambda k: dist[k])
            if cur == "__goal__" or dist[cur] == float("inf"):
                break
            unvisited.remove(cur)
            for nxt, w in adj[cur]:
                if nxt in unvisited and dist[cur] + w < dist[nxt]:
                    dist[nxt] = dist[cur] + w
                    prev[nxt] = cur

        if dist["__goal__"] == float("inf"):
            return None

        path: list[Point] = []
        curr: str | None = "__goal__"
        while curr is not None:
            path.append(nodes[curr])
            curr = prev[curr]
        path.reverse()
        return path


DEFAULT_IZBA_NAVMESH = RoomNavMesh(
    room_id="izba",
    walkable_polygon=[
        (134., 606.), (437., 606.), (490., 845.), (232., 852.),
        (170., 790.), (112., 720.),
    ],
    obstacles=[
        # D3, 540 × 960. Closed hatch is flush with the floor. The chest
        # and the elder block only their footprints, leaving a route between.
        # The stove sits against the wall. Keep the boot centre clear
        # of the plinth, including its right return and the rear gap.
        [(5., 560.), (196., 560.), (196., 646.), (144., 666.), (5., 645.)],
        [(193., 642.), (277., 616.), (315., 642.), (315., 686.), (240., 708.), (193., 686.)],
        [(343., 631.), (392., 631.), (392., 664.), (343., 664.)],
        [(110., 715.), (156., 767.), (215., 857.), (90., 862.)],
    ],
    waypoints={
        "wp_aisle": (321., 690.),
        "wp_north": (321., 618.),
        "wp_rear": (201., 611.),
        "wp_stove": (165.0, 675.0),
        "wp_chest": (247., 723.),
        "wp_bed": (218., 789.),
        "wp_window": (429., 622.),
        "wp_door": (440.0, 675.0),
        "wp_south_west": (185.0, 765.0),
        "wp_south_east": (415.0, 765.0),
        "wp_hatch_stand": (285.0, 735.0),
    },
    edges=[
        ("wp_chest", "wp_south_west"),
        ("wp_aisle", "wp_north"),
        ("wp_north", "wp_rear"),
        ("wp_hatch_stand", "wp_chest"),
        ("wp_north", "wp_window"),
        ("wp_aisle", "wp_door"),
        ("wp_aisle", "wp_hatch_stand"),
        ("wp_south_west", "wp_bed"),
        ("wp_window", "wp_door"),
        ("wp_stove", "wp_south_west"),
        ("wp_south_west", "wp_hatch_stand"),
        ("wp_hatch_stand", "wp_south_east"),
        ("wp_south_east", "wp_door"),
    ],
)

# The shared cabin uses separate, movable props. Keep the introductory scene's
# baked-in layout and navigation unchanged for heroes who are still learning.
LIVING_IZBA_NAVMESH = RoomNavMesh(
    room_id="izba",
    walkable_polygon=DEFAULT_IZBA_NAVMESH.walkable_polygon,
    obstacles=[
        # 540×960 front plinth edge reaches y≈624 on all stove PNG states.
        # Keep a small clearance at y=628 and sort the stove art at that depth.
        [(87., 575.), (254., 575.), (254., 612.), (217., 628.), (105., 617.)],  # stove
        # Logs sit left of the walkable floor. The coffer is just below the window.
        [(30., 619.), (90., 619.), (91., 646.), (65., 653.), (27., 649.)],  # logs
        [(287., 570.), (394., 570.), (394., 594.), (376., 609.), (324., 620.), (287., 608.)],  # chest
        # Borislav stands by the logs at (61, 673), outside the walkable floor.
        [(75., 717.), (125., 728.), (169., 789.), (180., 832.), (154., 858.), (91., 840.), (65., 757.)],  # bed
    ],
    waypoints={
        **DEFAULT_IZBA_NAVMESH.waypoints,
        "wp_north": (335., 675.),
        "wp_rear": (201., 646.),
        "wp_stove": (187., 651.),
        "wp_chest": (331., 638.),
        "wp_bed": (218., 805.),
        "wp_window": (406., 683.),
    },
    edges=DEFAULT_IZBA_NAVMESH.edges,
)


DEFAULT_CELLAR_1_NAVMESH = RoomNavMesh(
    room_id="cellar_1",
    # Floor below the workbench, stool and arched doorway (540 x 960).
    walkable_polygon=[(94., 801.), (285., 748.), (352., 744.), (430., 778.),
                      (445., 849.), (335., 889.), (117., 863.)],
    obstacles=[[(98., 740.), (208., 740.), (208., 787.), (98., 803.)]],
    waypoints={
        "wp_stairs": (309., 806.),
        "wp_workbench": (192., 814.),
        "wp_rune_door": (380., 791.),
        "wp_center": (277., 835.),
    },
    edges=[
        ("wp_stairs", "wp_workbench"),
        ("wp_stairs", "wp_rune_door"),
        ("wp_workbench", "wp_center"),
        ("wp_rune_door", "wp_center"),
    ],
)

DEFAULT_BUTCHERY_2_NAVMESH = RoomNavMesh(
    room_id="butchery_2",
    # Verified against published 041/cellar.webp and reused layered props.
    walkable_polygon=[(292.,620.),(385.,607.),(465.,626.),(487.,665.),(487.,722.),
                      (469.,774.),(448.,862.),(351.,895.),(140.,881.),(78.,852.),
                      (68.,798.),(112.,733.),(194.,682.),(239.,659.)],
    obstacles=[
        [(383.,602.),(454.,602.),(461.,625.),(435.,638.),(386.,625.)], # stairs
        [(77.,715.),(208.,715.),(208.,752.),(175.,769.),(82.,767.)], # cut table
        [(350.,705.),(482.,704.),(482.,733.),(441.,750.),(352.,748.)], # leatherwork
        [(58.,800.),(145.,800.),(145.,836.),(102.,846.),(55.,835.)], # chest
        [(116.,643.),(211.,643.),(211.,671.),(188.,678.),(118.,678.)], # drying shelf
        [(370.,805.),(441.,827.),(411.,868.),(324.,840.)], # sealed/actual lower hatch
    ],
    waypoints={"wp_stairs":(402.,647.),"wp_ledger":(275.,677.),"wp_table172":(230.,774.),
               "wp_vat172":(326.,767.),"wp_drying172":(225.,702.),"wp_chest":(172.,847.),
               "wp_center":(275.,820.),"wp_lower_hatch174":(315.,818.)},
    edges=[("wp_stairs","wp_ledger"),("wp_stairs","wp_vat172"),("wp_ledger","wp_table172"),
           ("wp_ledger","wp_vat172"),("wp_table172","wp_center"),("wp_vat172","wp_center"),
           ("wp_chest","wp_center"),("wp_table172","wp_chest"),("wp_drying172","wp_ledger"),
           ("wp_drying172","wp_table172"),("wp_lower_hatch174","wp_center"),("wp_lower_hatch174","wp_vat172")],
)

DEFAULT_SMELTERY_3_NAVMESH = RoomNavMesh(
    room_id="smeltery_3",
    walkable_polygon=[(292.,630.),(358.,610.),(403.,618.),(440.,660.),(478.,714.),
                      (485.,820.),(450.,889.),(152.,905.),(55.,860.),(45.,813.),
                      (66.,762.),(166.,710.),(230.,680.),(268.,644.)],
    obstacles=[
        [(310.,590.),(405.,590.),(410.,616.),(388.,635.),(319.,626.)], # stairs
        [(45.,713.),(185.,713.),(197.,752.),(162.,779.),(67.,775.)], # forge
        [(380.,668.),(465.,668.),(459.,699.),(408.,709.),(380.,699.)], # grindstone
        [(370.,757.),(461.,757.),(460.,782.),(423.,793.),(370.,786.)], # anvil
        [(51.,825.),(142.,825.),(140.,855.),(96.,865.),(52.,850.)], # common chest
        [(344.,826.),(430.,826.),(440.,850.),(410.,874.),(354.,861.)], # lower hatch
    ],
    waypoints={"wp_stairs":(365.,648.),"wp_ledge":(270.,668.),"wp_forge174":(209.,785.),
               "wp_anvil174":(335.,786.),"wp_grind174":(349.,716.),
               "wp_chest":(169.,871.),"wp_center":(272.,840.),"wp_lower_hatch176":(325.,835.)},
    edges=[("wp_stairs","wp_ledge"),("wp_stairs","wp_grind174"),
           ("wp_ledge","wp_forge174"),("wp_ledge","wp_grind174"),
           ("wp_forge174","wp_center"),("wp_forge174","wp_chest"),
           ("wp_anvil174","wp_center"),("wp_chest","wp_center"),
           ("wp_grind174","wp_anvil174"),("wp_lower_hatch176","wp_center"),("wp_lower_hatch176","wp_anvil174")],
)

DEFAULT_HERBALIST_4_NAVMESH = RoomNavMesh(
    room_id="herbalist_4",
    walkable_polygon=[(240,630),(326,608),(405,635),(465,664),(478,699),(476,775),
                      (495,862),(472,911),(137,911),(44,863),(45,796),(90,734),(142,690),(198,662)],
    obstacles=[
        [(271,590),(365,590),(382,617),(359,634),(287,630)],
        [(75,666),(190,666),(198,700),(170,717),(77,710)],
        [(350,732),(473,732),(472,767),(450,788),(365,783)],
        [(51,778),(174,778),(181,801),(152,820),(75,816)],
        [(388,824),(475,823),(477,860),(446,877),(390,860)],
        # The closed seal occupies a flush stair tread. Its physical opening
        # is at the extreme southwest edge, outside the traversal line.
    ],
    waypoints={"wp_stairs":(337,654),"wp_shelf":(218,704),"wp_ledger":(301,681),
               "wp_healer":(327,767),"wp_cauldron":(206,807),"wp_chest":(357,879),"wp_center":(280,852),"wp_lower_hatch194":(185,875)},
    edges=[("wp_stairs","wp_shelf"),("wp_stairs","wp_ledger"),("wp_shelf","wp_ledger"),
           ("wp_shelf","wp_cauldron"),("wp_ledger","wp_healer"),("wp_healer","wp_center"),
           ("wp_cauldron","wp_center"),("wp_center","wp_chest"),("wp_center","wp_lower_hatch194"),("wp_cauldron","wp_lower_hatch194")],
)

DEFAULT_SANCTUM_5_NAVMESH = RoomNavMesh(
    room_id="sanctum_5",
    # Near floor, platform and side arch; exclude the sealed far passage.
    walkable_polygon=[(115,643),(215,644),(250,621),(452,621),(468,706),(468,800),(503,921),(45,921),(36,824),(81,746),(105,696)],
    obstacles=[[(350,687),(452,687),(452,718),(350,718)]],
    waypoints={"wp_stairs":(150,669),"wp_altar":(329,729),"wp_center":(280,792),
               "wp_left":(155,771),"wp_right":(417,781),"wp_south":(275,876),"wp_upper":(285,652)},
    edges=[("wp_stairs","wp_left"),("wp_stairs","wp_upper"),("wp_upper","wp_altar"),
           ("wp_left","wp_center"),("wp_center","wp_altar"),("wp_center","wp_right"),
           ("wp_center","wp_south"),("wp_right","wp_south")],
)

FLOOR_TRANSITIONS: dict[tuple[str, str], FloorTransition] = {
    ("izba", "cellar_1"): FloorTransition("izba", "cellar_1", 1, "izba_hatch", (285.0, 735.0)),
    ("cellar_1", "izba"): FloorTransition("cellar_1", "izba", 1, "cellar1_stairs_up", (309., 806.)),
    ("cellar_1", "butchery_2"): FloorTransition("cellar_1", "butchery_2", 2, "rune_door172", (380.,791.)),
    ("butchery_2", "cellar_1"): FloorTransition("butchery_2", "cellar_1", 1, "butchery2_stairs_up", (402.,647.)),
    ("butchery_2", "smeltery_3"): FloorTransition("butchery_2", "smeltery_3", 3, "lower_hatch174", (315.,818.)),
    ("smeltery_3", "butchery_2"): FloorTransition("smeltery_3", "butchery_2", 2, "smeltery3_stairs_up", (365.,648.)),
    ("smeltery_3", "herbalist_4"): FloorTransition("smeltery_3", "herbalist_4", 4, "lower_hatch176", (325.,835.)),
    ("herbalist_4", "smeltery_3"): FloorTransition("herbalist_4", "smeltery_3", 3, "herbalist4_stairs_up", (337.,654.)),
    ("herbalist_4","sanctum_5"): FloorTransition("herbalist_4","sanctum_5",5,"lower_hatch194",(185,875)),
    ("sanctum_5","herbalist_4"): FloorTransition("sanctum_5","herbalist_4",4,"sanctum5_side_arch",(150,669)),
}


def can_transition_floor(from_room: str, to_room: str, unlocked_floors: set[int]) -> bool:
    tr = FLOOR_TRANSITIONS.get((from_room, to_room))
    if not tr:
        return False
    return tr.required_floor_unlocked in unlocked_floors
