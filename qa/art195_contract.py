"""Derivative integrity (no original files or new public source manifest)."""
from pathlib import Path
import hashlib
from art165_contract import dimensions

FILES = {
    "195_09_01_MILL": (153684,"8614ad597661f2030730c169e72e14708c63d1fa0c9d97544f3ce5a0f9ec5899"),
    "195_09_02_SCALES": (126270,"ecb7057c439b3f92e725143ad7db6b4989c9b6133fdc1031d3470383ccc2b896"),
    "195_10_01_REEDS": (226062,"00940b18c37f07f4f88dff9964d441c98907c9f8e54dad025c5788e627d804b1"),
    "195_10_02_HANDS": (223328,"98389918df6cc62fbc7ba7b95c0078ed83b9682069cc7984140a4e3db2ed2b50"),
    "195_11_01_WOODCUTTER": (208738,"c7e3bf690e52daceed9ce05153d478fe4acedb4d46a44c47322fc568210e39ae"),
    "195_11_02_OVERCOAT": (193102,"42a775e6e86e4945967ff18e1b12bcf4522ea6e07b6ca42ad81b644f2a61723a"),
    "195_12_01_WINCH": (177498,"e30f82945b11da2b48da57ee9069584eac44eb86d08f3c3347e9b292cb349f38"),
}


def main():
    folder = Path(__file__).resolve().parents[1] / "frontend/public/assets/195-adventures"
    assert {p.name for p in folder.iterdir()} == {key + ".webp" for key in FILES}
    total = 0
    for key, (size, sha) in FILES.items():
        data = (folder / (key + ".webp")).read_bytes()
        assert len(data) == size and dimensions(data) == (1344,756)
        assert hashlib.sha256(data).hexdigest() == sha
        total += size
    print(f"SHR-ART-195: {len(FILES)} verified WebP, {total} bytes")


if __name__ == "__main__":
    main()
