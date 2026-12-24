# SHR-DEV-190 — рабочая основа двух вещей (до получения графики)

**Историческая запись подготовительного этапа.** Текущая интеграция описана в [SHRON_190_ROAD_WARDROBE.md](SHRON_190_ROAD_WARDROBE.md). Ниже — исходный подготовительный контракт; runtime теперь проверяет точные ID и сохраняет оригинальные части поддоспешника; ожидание ресурсов завершено. Не устанавливать. База — принятый 0.8.40. Версия приложения, backend, frontend, экономические данные, сохранения и существующие ассеты не изменены. Включение новых визуальных слоёв намеренно отсутствует: ни одного PNG/WebP или «примерной» подмены.

## Точные предметы

| ID | Канонический шаблон | Слот | Редкость | Что ждём |
|---|---|---|---|---|
| `160_road_coat` | `hide_coat` | BODY | UNCOMMON | Дорожный кожаный поддоспешник: 2 PREVIEW + 2 OVERLAY, 832×1248 RGBA; существующая иконка 161 остаётся |
| `160_firm_lapti` | `bast_lapti` | BOOTS (FEET нормализуется) | UNCOMMON | Двойные ходовые лапти: 2 PREVIEW + 2 OVERLAY 832×1248 RGBA, отдельная ICON: полученный PNG 1024×1024 RGBA, выход 256×256 WebP |

Доноры — Охотник и Кожевница; семь индивидуальных корригированных посадок уже проверенной технологией 187. Поддоспешник без рукавов/меха: исходные рукава, кисти, волосы, лицо, плечи, суставы не стирать. Стопы — точные 18 опор, независимая голень и стопа, исходная линия земли. Предыдущие уже утверждённые предметы и кисть Странника не перерисовывать.

Референсы уже собраны в закрытом наборе `SHR-DEV-189`; использовать две соответствующие папки и прежний утверждённый бриф, не заказывать повторно. Никаких закрытых ссылок/байтов в runtime manifest.

## 1. Приёмка исходников — ничего ещё не публикуется

Нормализовать **копии** имен в отдельной приватной рабочей папке, оригиналы не перемещать:

```
private_source/
  160_road_coat/
    hunter-PREVIEW.png
    hunter-OVERLAY.png
    leatherworker-PREVIEW.png
    leatherworker-OVERLAY.png
  160_firm_lapti/
    hunter-PREVIEW.png
    hunter-OVERLAY.png
    leatherworker-PREVIEW.png
    leatherworker-OVERLAY.png
    ICON.png
```

Команда (Python 3.12, Pillow):

```bash
python tools/wardrobe190/art190.py source /path/to/private_source
```

Возвращает только отчет: 9 файлов, размеры, SHA256, объём, альфа. Отклоняет отсутствие/лишний файл, неверный формат/каналы/размер, непрозрачный или пустой альфа-канал, анимацию, симлинки и совпадающие байты. Не изменяет/копирует файлы. **Технический входной контроль не означает художественную приёмку.**

## 2. Снятие текущих координат девяти ригов

```bash
node --experimental-strip-types tools/wardrobe190/contract190.mjs --anchors > /path/to/private_work/rig-anchors.json
```

Отчёт читает реальные девять ригов 179D и проверяет SHA256 каждого базового атласа. Содержит exact preset, ground, sourceSize, 18 sole anchors, все id/parent/pivot/origin/scale/rect/z. Размер системы координат прежний 832×1248. Не использует чужую внешность и не создаёт изображения. Позволяет отработать два donor fit и индивидуальные трансформации без повторного ручного сбора геометрии.

## 3. Приватный gate готовых fitted производных

После визуальной ручной сегментации OVERLAY, сверки PREVIEW и семи индивидуальных коррекций подготовить **ровно**:

```
private_staging/
  160_road_coat/
    hunter-road-coat.json / hunter-road-coat.webp
    ... остальные восемь model IDs
  160_firm_lapti/
    hunter-160_firm_lapti.json / hunter-160_firm_lapti.webp
    ... остальные восемь model IDs
  160_firm_lapti-icon.webp
```

Model IDs: male, female, hunter, fisher, herbalist, guardsman, fisherman, craftsman, leatherworker. Свой exact preset и baseAtlasSha256. Формат manifest — прежний version=1 (model, preset, item, sourceSize, atlas.src/width/height/sha256, parts, suppress), **item — новый точный ID, не canonical base**. Не перезаписывать чьи-либо базовые файлы. Сегменты используют прежние bone parent, pivot, rect, origin, scale, z; нахлёсты одежды проверять визуально.

```bash
node --experimental-strip-types tools/wardrobe190/contract190.mjs --stage /path/to/private_staging
```

Gate проверяет точный набор из 18 fit manifests + 18 WebP + новой иконки; файл-путь не может уйти из своей папки; точные canonical IDs проверяются **в памяти** через существующий normalizeCoat179d / normalizeShoe179d, не подменяют сохранённые вещи/имена файлов. Прежние ограничения размеров, rect, parent, pivot, SHA, duplicate part и suppress остаются. Дополнительный road-guard сохраняет базовые рукава и не допускает arm/cuff/sleeve/elbow в suppress или новый рукав. Проверяет совместимость suppress наборов, наличие анатомии, attachment FK для всех 21 текущих клипов; фактическое RGBA WebP, SHA256, размер и непустую альфу каждого сегмента, 18 видимых подошв (до 3 source px, окрестность соответствующей опоры), не принимает идентичные байты старой графики/других производных. Предельные encoded размеры соответствуют runtime lease 179D: BODY 2 MiB, BOOTS 512 KiB, иконка 512 KiB. Выводит измеренные encoded/decoded bytes для последующего сравнения.

**Gate не утверждает рисунок**, посадку воротника/кожи/полос ткани, художественную читаемость в масштабе телефона, fps, нагрев. За основу визуальной приёмки взять прежние fit checks 185/187 и реальную подписанную игру. На дату подготовки новых исходников нет, стадия source/stage не может дать положительный результат. Никакие placeholder изображения не созданы.

## 4. Только после получения графики и отдельной публикационной приёмки

1. Расширить явный mapping визуальных ID в `backend/app/domains/world/visual182.py`: exact template_code, item category ARMOR, standard normalized slot, `equipment160` + `equipment160Meta.rarity=UNCOMMON` + `custom_name`, unique occupied slot и положительная durability. Нельзя называть оба новых предмета RARE и ослаблять уже строгие проверки wolf/raven. Только read-only projection; no mutations, no migrations. Сохранить публичный ограниченный DTO для соседей и старый боевой gearKit.
2. Добавить **только** принятые item names, slots и target-specific paths в `hero179dCoat.ts`, `hero179dShoes.ts`, `hero179dModel.ts`, `wardrobe179e.ts`. Не ослаблять parser и невозможность чужого rig. Добавить road-only suppress guard из preflight, поддержать тот же exact mask контракт в runtime. Существующий loader/lease already checks hash, type and dimensions; на missing/invalid art сохранить прежний fallback визуально, а не подставлять волчью куртку/вороньи сапоги. Не менять `prop189`, `grip189` и contact/hit timings.
3. Индивидуальная иконка 160_firm_lapti в `Artwork.tsx` для того же variant ID; road icon уже опубликована `161-items/160_road_coat.webp`, SHA256 `58fe58670a781cb06b074a34ae8da2374b6d1c9cf4d467486181741bc965b52a`. Не изменять её. Посчитать реально подготовленные производные, запросить точное разрешение; ожидаемо 19 WebP + 18 fit manifests (+ при необходимости отдельный очищенный icon manifest, посчитать до запроса). Закрытый PNG, PREVIEW и исходная папка не публикуются.
4. После того как новые art assets и runtime mapping прошли проверку, снять guard «dormant» в foundation self-test или перенести его в отрицательные тесты невалидного/отсутствующего набора. Прежние `qa/hero179r1_coat.mjs`, `qa/hero179r1_shoes.mjs`, `qa/hero179e_projection.mjs`, `backend/tests/test_visual187.py`, `test_visual182.py`, подписанные тесты 189 и Shelter расширять **только** на точечный новый случай. Test matrix: exact metadata, wrong base/name/rarity/category/slot, broken/double, no artwork fallback; 9 моделей × два fit, five viewport widths; local preview/cancel no writes, actual equip, travel/home, neighbours, actual battle, hide/background disposal, stable resource counters. Contact geometry, gameplay state, recipe, rarity, item ID и баланс неизменны.
5. Новый кандидат 0.8.41 только после реальных assets + визуальной приёмки. Не увеличивать версию этой preparatory ветки. Полный native CI после активации, не объявлять текущий offline self-test визуальной приёмкой и не измерять по нему физический iPhone.

## Что уже проверено в подготовке

```bash
node --experimental-strip-types tools/wardrobe190/contract190.mjs --self-test
```

- 9 точных базовых ригов; 357 якорей в отчёте; 18 контрактов новых fit в памяти с метаданными существующего публичного базового слоя; 144 проверки неизменённых selectors и fallback; 198 отрицательных структурных мутаций; 108 566 проверок attachment на **старых метаданных**, не на несуществующих новых слоях.
- Python image path: 18 реальных 187 raven boot sole проверок, 18 неверных checksum/размеров отвергнуты; существующая road icon проверена.
- Missing source and stage rejected. No image, deploy, game/test save changes. Новая графика и физический iPhone не проверялись.
