from __future__ import annotations
import logging
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, TypeVar
logger = logging.getLogger("skhron.event_bus")
@dataclass(frozen=True)
class DomainEvent:
    event_id: uuid.UUID = field(default_factory=uuid.uuid4, kw_only=True)
    occurred_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc),
        kw_only=True,
    )
@dataclass(frozen=True)
class OnboardingStepCompleted(DomainEvent):
    hut_id: uuid.UUID
    char_id: uuid.UUID
    step: int
    metadata: dict[str, Any] = field(default_factory=dict)
@dataclass(frozen=True)
class TraitShifted(DomainEvent):
    char_id: uuid.UUID
    trait_code: str
    delta: int
    new_value: int
@dataclass(frozen=True)
class SkillExpGained(DomainEvent):
    char_id: uuid.UUID
    skill_code: str
    exp_gained: int
    new_level: int
@dataclass(frozen=True)
class ItemCrafted(DomainEvent):
    hut_id: uuid.UUID
    char_id: uuid.UUID
    recipe_code: str
    quality_score: int
    rarity: str
    is_new_discovery: bool = False
@dataclass(frozen=True)
class CraftFailed(DomainEvent):
    hut_id: uuid.UUID
    char_id: uuid.UUID
    workbench_level: int
    scrap_gained: dict[str, int] = field(default_factory=dict)
@dataclass(frozen=True)
class ItemSalvaged(DomainEvent):
    hut_id: uuid.UUID
    char_id: uuid.UUID
    template_code: str
    rarity: str
    scrap_gained: dict[str, int] = field(default_factory=dict)
    discovered_recipe: str | None = None
E = TypeVar("E", bound=DomainEvent)
EventHandler = Callable[[Any], Awaitable[None]]
class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[type[DomainEvent], list[EventHandler]] = defaultdict(list)
    def subscribe(self, event_type: type[E], handler: Callable[[E], Awaitable[None]]) -> None:
        if handler not in self._subscribers[event_type]:
            self._subscribers[event_type].append(handler)
            logger.debug("Подписчик %s привязан к %s", handler.__name__, event_type.__name__)
    async def publish(self, event: DomainEvent) -> None:
        handlers = self._subscribers.get(type(event), [])
        for handler in handlers:
            try:
                await handler(event)
            except Exception:
                logger.exception(
                    "Ошибка при обработке события %s в %s",
                    type(event).__name__,
                    handler.__name__,
                )
event_bus = EventBus()
