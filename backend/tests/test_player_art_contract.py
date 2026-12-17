"""Player artwork must not expose internal layout previews."""
from pathlib import Path
import re


def test_no_technical_previews_inside_player_assets():
    root = Path(__file__).resolve().parents[2] / "frontend"
    assets = root / "public" / "assets"
    assert assets.is_dir()
    reserved = re.compile(
        r"(?:^|[\-_.])(?:preview|mockup|wireframe|debug|screenshot|contact[-_]?sheet|technical|collision)(?:[\-_.]|$)",
        re.IGNORECASE,
    )
    files = [str(path.relative_to(assets)) for path in assets.rglob("*")
             if path.is_file() and any(reserved.search(part) for part in path.relative_to(assets).parts)]
    assert not files, "Keep technical reference images outside frontend/public/assets"
