from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel

from app.core.config import settings
from app.core.game_data import game_data_manager

router = APIRouter(prefix="/admin", tags=["admin"])


def verify_admin_token(x_admin_token: str = Header(..., alias="X-Admin-Token")) -> None:
    if x_admin_token != settings.admin_reload_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Неверный токен администратора",
        )


class ReloadResponse(BaseModel):
    status: str
    revision_hash: str
    loaded_at: str
    source_files: dict[str, str]
    counts: dict[str, int]


@router.post(
    "/reload-config",
    response_model=ReloadResponse,
    dependencies=[Depends(verify_admin_token)],
)
async def reload_game_config() -> ReloadResponse:
    try:
        snapshot = await game_data_manager.reload(trigger="http_admin_endpoint")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Ошибка валидации конфигов game_data/ (предыдущая версия сохранена): {exc}",
        ) from exc

    return ReloadResponse(
        status="reloaded",
        revision_hash=snapshot.revision_hash,
        loaded_at=snapshot.loaded_at.isoformat(),
        source_files=snapshot.source_files,
        counts={
            "perks": len(snapshot.materials_genes.perks),
            "materials": len(snapshot.materials_genes.materials),
            "recipes": len(snapshot.recipes_riddles.recipes),
            "riddles": len(snapshot.recipes_riddles.riddles),
        },
    )


@router.get(
    "/config-status",
    response_model=ReloadResponse,
    dependencies=[Depends(verify_admin_token)],
)
async def get_config_status() -> ReloadResponse:
    snapshot = game_data_manager.current
    return ReloadResponse(
        status="active",
        revision_hash=snapshot.revision_hash,
        loaded_at=snapshot.loaded_at.isoformat(),
        source_files=snapshot.source_files,
        counts={
            "perks": len(snapshot.materials_genes.perks),
            "materials": len(snapshot.materials_genes.materials),
            "recipes": len(snapshot.recipes_riddles.recipes),
            "riddles": len(snapshot.recipes_riddles.riddles),
        },
    )
