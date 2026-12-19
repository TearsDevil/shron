"""Install only the eight accepted trophy derivatives for a local review build."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ARCHIVE = '6ab36b3554ed51a0f07f9d4792fbfe683b5aeba90caaddf7ab5d84aa83ca10a5'
FILES = {
    'hunt_trophy_mavka_wreath': ('04_mavka_withered_wreath', 'd934f72e32b5dfac344e7afd290e6d2c21a9931922e6cb8d409ac7fafdae9010'),
    'hunt_trophy_wolf_pelt': ('05_slope_wolf_pelt', '0df6a8e5afa4834261968c7bdf24c56f1b77cb776de3155026d2de4e73f58a7f'),
    'hunt_trophy_bell_raven_feather': ('06_bell_raven_feather_ring', 'a70ce9aefc3333409434c21e33a94cf0d10dec2948911b466b3cd20b1e27359a'),
    'hunt_trophy_guard_shard': ('07_boundary_guard_stone_shard', 'd319014684a84f56ad4198418623564e2b0e778f8ab6150ab1df0c7aa4262931'),
    'hunt_trophy_leech_gland': ('08_leech_master_gland', '30c2b319efde77745176d3fd0e46f096e45bb0d1994d3f3979abb95ff4301df8'),
    'hunt_trophy_hunter_bone_hook': ('09_mire_hunter_bone_hook', '60af23b1772d2e59aa46b1e76c08ff34e39ba9af5e5e39960a4e3b63a122bf8c'),
    'hunt_trophy_frost_heart': ('10_frost_wanderer_ice_heart', 'ca8fb223f69c32f33a9d51b2fd11048e5eef5254d08af8d8dbef61bd69c0c194'),
    'hunt_trophy_watch_badge': ('11_lost_sentinel_broken_badge', '6079944a3c38de5e21073e5ab1d885677ce91614deebc286986a65ee9f37d6ef'),
}


def stage(archive: Path, destination: Path) -> int:
    if sha256(archive.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError('Private source archive does not match the reviewed edition')
    with ZipFile(archive) as source:
        payload = {}
        for code, (stem, digest) in FILES.items():
            raw = source.read(f'reference-only-trophies/{stem}.webp')
            if sha256(raw).hexdigest() != digest or raw[:4] != b'RIFF' or raw[8:12] != b'WEBP':
                raise ValueError(f'Unexpected derivative: {code}')
            payload[code + '.webp'] = raw
    if destination.is_symlink() or any(
        p.is_symlink() or p.name not in payload for p in destination.glob('*')
    ):
        raise ValueError('Review folder must contain only regular allowlisted files')
    destination.mkdir(parents=True, exist_ok=True)
    for name, raw in payload.items():
        (destination / name).write_bytes(raw)
    return sum(map(len, payload.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args = parser.parse_args()
    print(f'{len(FILES)} verified WebP, {stage(args.archive, Path("frontend/public/assets/hunt088-private"))} bytes')
