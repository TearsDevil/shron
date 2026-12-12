export type StoveState = "COLD" | "PREPARED" | "IGNITING" | "BURNING" | "DYING" | "EXTINGUISHED";
export type HatchState = "CLOSED" | "LOCKED" | "UNLOCKING" | "OPENING" | "OPEN" | "CLOSING";
export type DoorState = "CLOSED" | "OPENING" | "OPEN" | "CLOSING" | "LOCKED" | "DAMAGED";
export type ChestState = "CLOSED" | "OPENING" | "OPEN" | "CLOSING";
export type WorkbenchState = "IDLE" | "IN_USE" | "CRAFTING" | "COMPLETED";

export interface WorldObjectStates {
  stove: StoveState;
  hatch: HatchState;
  door: DoorState;
  chest: ChestState;
  workbench: WorkbenchState;
}

export interface WorldSnapshotPayload {
  revision: number;
  objects: WorldObjectStates;
  unlockedFloors: number[];
  isNight: boolean;
}

export interface StateDeltaEvent {
  revision: number;
  objectKey?: keyof WorldObjectStates;
  nextState?: WorldObjectStates[keyof WorldObjectStates];
  unlockedFloors?: number[];
  isNight?: boolean;
}

export interface SyncStoreState {
  revision: number;
  snapshot: WorldSnapshotPayload;
  visualQueue: StateDeltaEvent[];
}

export function createInitialSyncState(): SyncStoreState {
  const initialSnapshot: WorldSnapshotPayload = {
    revision: 0,
    objects: {
      stove: "COLD",
      hatch: "LOCKED",
      door: "CLOSED",
      chest: "CLOSED",
      workbench: "IDLE",
    },
    unlockedFloors: [],
    isNight: false,
  };
  return {
    revision: 0,
    snapshot: initialSnapshot,
    visualQueue: [],
  };
}

/**
 * Полный авторитетный серверный снимок всегда восстанавливает актуальное состояние мира,
 * даже если клиент пропустил промежуточные анимационные события.
 */
export function applyAuthoritativeSnapshot(
  prev: SyncStoreState,
  incoming: WorldSnapshotPayload
): SyncStoreState {
  if (incoming.revision < prev.revision) {
    return prev;
  }
  return {
    revision: incoming.revision,
    snapshot: {
      revision: incoming.revision,
      objects: { ...incoming.objects },
      unlockedFloors: [...incoming.unlockedFloors],
      isNight: incoming.isNight,
    },
    visualQueue: [],
  };
}

/**
 * Применяет последовательное событие только при revision > текущего; устаревшие события отбрасываются.
 */
export function applyStateDeltaEvent(
  prev: SyncStoreState,
  ev: StateDeltaEvent
): SyncStoreState {
  if (ev.revision <= prev.revision) {
    return prev;
  }
  const nextObjects = { ...prev.snapshot.objects };
  if (ev.objectKey && ev.nextState) {
    (nextObjects[ev.objectKey] as string) = ev.nextState;
  }
  const nextSnapshot: WorldSnapshotPayload = {
    revision: ev.revision,
    objects: nextObjects,
    unlockedFloors: ev.unlockedFloors ? [...ev.unlockedFloors] : [...prev.snapshot.unlockedFloors],
    isNight: ev.isNight !== undefined ? ev.isNight : prev.snapshot.isNight,
  };
  return {
    revision: ev.revision,
    snapshot: nextSnapshot,
    visualQueue: [...prev.visualQueue.slice(-16), ev],
  };
}
