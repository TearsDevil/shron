# 0.7.7: восемь проверенных закрытых WebP

SHR-DEV-090A. **Не опубликованы.** Это перечень для отдельного решения владельца, не разрешение на раздачу. Источник — проверенные производные SHR-ART-041, а не оригиналы. Сохранены существующие правила исключения из Git и Docker, флаг закрытой сборки выключен по умолчанию. В обычной сборке все награды видимы через ранее опубликованный нейтральный значок.

Пути назначения: frontend/public/assets/hunt088-private/ + имя из первого столбца. Ожидаемые свойства: WebP, 256×256, прозрачность, суммарно 112 048 байт. Контрольные суммы сверены с фактическим закрытым архивом и побайтно с каждым из восьми деривативов.

| Файл назначения | Исходный дериватив SHR-ART-041 | Байты | SHA-256 |
|---|---|---:|---|
| hunt_trophy_mavka_wreath.webp | 04_mavka_withered_wreath.webp | 25794 | d934f72e32b5dfac344e7afd290e6d2c21a9931922e6cb8d409ac7fafdae9010 |
| hunt_trophy_wolf_pelt.webp | 05_slope_wolf_pelt.webp | 15224 | 0df6a8e5afa4834261968c7bdf24c56f1b77cb776de3155026d2de4e73f58a7f |
| hunt_trophy_bell_raven_feather.webp | 06_bell_raven_feather_ring.webp | 10040 | a70ce9aefc3333409434c21e33a94cf0d10dec2948911b466b3cd20b1e27359a |
| hunt_trophy_guard_shard.webp | 07_boundary_guard_stone_shard.webp | 13522 | d319014684a84f56ad4198418623564e2b0e778f8ab6150ab1df0c7aa4262931 |
| hunt_trophy_leech_gland.webp | 08_leech_master_gland.webp | 7450 | 30c2b319efde77745176d3fd0e46f096e45bb0d1994d3f3979abb95ff4301df8 |
| hunt_trophy_hunter_bone_hook.webp | 09_mire_hunter_bone_hook.webp | 11822 | 60af23b1772d2e59aa46b1e76c08ff34e39ba9af5e5e39960a4e3b63a122bf8c |
| hunt_trophy_frost_heart.webp | 10_frost_wanderer_ice_heart.webp | 12412 | ca8fb223f69c32f33a9d51b2fd11048e5eef5254d08af8d8dbef61bd69c0c194 |
| hunt_trophy_watch_badge.webp | 11_lost_sentinel_broken_badge.webp | 15784 | 6079944a3c38de5e21073e5ab1d885677ce91614deebc286986a65ee9f37d6ef |

В резерве и вне списка: 01 Шишига, 02 Лесной Хорт, 03 спорная иконка Болотника. У «Болотного огонька» сохранён нейтральный значок; предмет настоящий. Не публиковать исходные PNG, общий архив, изображения в резерве или остальные файлы закрытой сборки.

Если владелец отдельно разрешит именно эти восемь производных, добавить ровно эти файлы и явное исключение для них в упаковке, собрать штатный публичный вариант, проверить каждый URL на HTTP 200 и image/webp, совпадение SHA-256, а также обычный fallback при ошибке. Проверить, что прежние 70 опубликованных изображений по-прежнему доступны. До этого раздавать только публичный fallback.
