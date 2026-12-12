export type Point2D = { x: number; y: number };

export interface RoomNavPolygon {
  roomId: string;
  walkable: Point2D[];
  obstacles: Point2D[][];
  waypoints: Record<string, Point2D>;
  edges: [string, string][];
}

export function isPointInPolygon(pt: Point2D, poly: Point2D[]): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i].x, yi = poly[i].y;
    const xj = poly[j].x, yj = poly[j].y;
    const intersect = yi > pt.y !== yj > pt.y && pt.x < ((xj - xi) * (pt.y - yi)) / (yj - yi || 1e-9) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

function segmentsIntersect(a: Point2D, b: Point2D, c: Point2D, d: Point2D): boolean {
  const ccw = (p1: Point2D, p2: Point2D, p3: Point2D) => (p3.y - p1.y) * (p2.x - p1.x) - (p2.y - p1.y) * (p3.x - p1.x);
  const d1 = ccw(a, b, c), d2 = ccw(a, b, d), d3 = ccw(c, d, a), d4 = ccw(c, d, b);
  return ((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0));
}

export function isWalkablePoint(nav: RoomNavPolygon, pt: Point2D): boolean {
  if (!isPointInPolygon(pt, nav.walkable)) return false;
  for (const obs of nav.obstacles) {
    if (isPointInPolygon(pt, obs)) return false;
  }
  return true;
}

export function isSegmentWalkable(nav: RoomNavPolygon, a: Point2D, b: Point2D): boolean {
  if (!isWalkablePoint(nav, a) || !isWalkablePoint(nav, b)) return false;
  const dist = Math.hypot(b.x - a.x, b.y - a.y);
  const steps = Math.max(4, Math.ceil(dist / 10));
  for (let i = 1; i < steps; i++) {
    const t = i / steps;
    if (!isWalkablePoint(nav, { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t })) return false;
  }
  for (const poly of [nav.walkable, ...nav.obstacles]) {
    for (let i = 0; i < poly.length; i++) {
      if (segmentsIntersect(a, b, poly[i], poly[(i + 1) % poly.length])) return false;
    }
  }
  return true;
}

export function computeRoute(nav: RoomNavPolygon, start: Point2D, goal: Point2D): Point2D[] | null {
  if (!isWalkablePoint(nav, start) || !isWalkablePoint(nav, goal)) return null;
  if (isSegmentWalkable(nav, start, goal)) return [start, goal];

  const nodes: Record<string, Point2D> = { __start__: start, __goal__: goal, ...nav.waypoints };
  const adj: Record<string, { to: string; w: number }[]> = {};
  for (const key of Object.keys(nodes)) adj[key] = [];

  for (const [u, v] of nav.edges) {
    if (nodes[u] && nodes[v] && isSegmentWalkable(nav, nodes[u], nodes[v])) {
      const w = Math.hypot(nodes[u].x - nodes[v].x, nodes[u].y - nodes[v].y);
      adj[u].push({ to: v, w });
      adj[v].push({ to: u, w });
    }
  }
  for (const [wp, pt] of Object.entries(nav.waypoints)) {
    if (isSegmentWalkable(nav, start, pt)) {
      const w = Math.hypot(start.x - pt.x, start.y - pt.y);
      adj.__start__.push({ to: wp, w });
      adj[wp].push({ to: "__start__", w });
    }
    if (isSegmentWalkable(nav, pt, goal)) {
      const w = Math.hypot(pt.x - goal.x, pt.y - goal.y);
      adj[wp].push({ to: "__goal__", w });
      adj.__goal__.push({ to: wp, w });
    }
  }

  const dist: Record<string, number> = {};
  const prev: Record<string, string | null> = {};
  const unvisited = new Set<string>(Object.keys(nodes));
  for (const k of unvisited) {
    dist[k] = Infinity;
    prev[k] = null;
  }
  dist.__start__ = 0;

  while (unvisited.size > 0) {
    let cur: string | null = null;
    for (const k of unvisited) {
      if (cur === null || dist[k] < dist[cur]) cur = k;
    }
    if (cur === null || cur === "__goal__" || dist[cur] === Infinity) break;
    unvisited.delete(cur);
    for (const edge of adj[cur]) {
      if (unvisited.has(edge.to) && dist[cur] + edge.w < dist[edge.to]) {
        dist[edge.to] = dist[cur] + edge.w;
        prev[edge.to] = cur;
      }
    }
  }

  if (dist.__goal__ === Infinity) return null;
  const route: Point2D[] = [];
  let cursor: string | null = "__goal__";
  while (cursor) {
    route.push(nodes[cursor]);
    cursor = prev[cursor];
  }
  return route.reverse();
}

/**
 * Безопасная интерполяция сетевой позиции с проверкой проходимости: не тянет персонажа сквозь препятствия.
 */
export function stepSafeInterpolatedPosition(
  nav: RoomNavPolygon,
  current: Point2D,
  serverTarget: Point2D,
  maxStepPx: number
): Point2D {
  const dx = serverTarget.x - current.x;
  const dy = serverTarget.y - current.y;
  const dist = Math.hypot(dx, dy);
  if (dist <= 0.5) return current;
  const ratio = Math.min(1, maxStepPx / dist);
  const candidate = { x: current.x + dx * ratio, y: current.y + dy * ratio };
  if (isWalkablePoint(nav, candidate) && isSegmentWalkable(nav, current, candidate)) {
    return candidate;
  }
  const detour = computeRoute(nav, current, serverTarget);
  if (detour && detour.length > 1) {
    const nxt = detour[1];
    const nd = Math.hypot(nxt.x - current.x, nxt.y - current.y);
    if (nd > 0.01) {
      const nr = Math.min(1, maxStepPx / nd);
      const stepPt = { x: current.x + (nxt.x - current.x) * nr, y: current.y + (nxt.y - current.y) * nr };
      if (isWalkablePoint(nav, stepPt)) return stepPt;
    }
  }
  return current;
}
