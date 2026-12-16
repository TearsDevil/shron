# Установки

Старт · 0.5.3 «Один очаг», d97d681106f9c1dc91ad0d3766a473e93721a5e9, dep-dcgjcd5bedkc73bjalsg.

Схрон 0.5.4 «Свет в окне». 7ae9da7a5fb4e3c9fbbaea2a95ab8fb2c6898847 · Render dep-dcgrn7gu01pc73eofmug · live 2026-12-15T22:15:26Z.

[CI 49660174830](https://github.com/TearsDevil/shron/actions/runs/49660174830) · [Снимки Chromium](https://github.com/TearsDevil/shron/actions/runs/49660174830/artifacts/16937361789) · [Проверка production](https://github.com/TearsDevil/shron/actions/runs/49660832113).

46 серверных тестов, сборка, PostgreSQL и сценарии 320×568, 390×844, 402×874, звук, чат, переходы, пара сессий. Проверена копия шести таблиц. Схема 0003_last_hearth без миграций. Для отката 0.5.3 d97d681106f9c1dc91ad0d3766a473e93721a5e9, dep-dcgjcd5bedkc73bjalsg.

Частичный этап. Использована опубликованная иллюстрация shron-welcome.jpg. На момент 0.5.4 публикация ожидала согласования. С версии 0.5.5 владелец разрешил публикацию производных без исходников. Холодный старт до выдачи HTML и физический iPhone не проверены. Дополнительная проверка в #19.

Проверено на 8cf46ceb81942b237baf2d592e42f08ece621b0d. [Тесты 49661433471](https://github.com/TearsDevil/shron/actions/runs/49661433471) прошли полностью, включая 402 после ожидания подтверждения выбора и 10 клиентов. [Production](https://github.com/TearsDevil/shron/actions/runs/49661433508) подтверждён. Повторный деплой не требуется.


0.5.5 «Лесная изба» · #20 · f6248a57965b4579756addc3f8e3684566c6d882 · Render dep-dch2ejom7kps73bc8kng live 16.12.2026 05:54 UTC. 20 производных D1/D2, авторизация и восстановление, заставка, интерфейс и восемь предметов.

[CI](https://github.com/TearsDevil/shron/actions/runs/49729716987) · 46 тестов, сборка, миграции на тестовой базе, Chromium 320/390/402, звук, восстановление и 10 клиентов. [Снимки](https://github.com/TearsDevil/shron/actions/runs/49729716987/artifacts/16966924667). [Production](https://github.com/TearsDevil/shron/actions/runs/49730392262) · SHA, health, ready, 0003_last_hearth, Telegram, 20/20 SHA-256. Первый сценарий не получил локальный файл без checkout. Исправлена передача эталонов, без повторной установки. Физический iPhone не проверен.

0.5.6 «Каменная мастерская» · #22 · 9fc0a402a28b2b8ae881def5c13fabd79b827b9b · Render dep-dch2hks0916s739o71ig live 16.12.2026 06:01 UTC. D4, ларь и метки D3. В избе сохранены маршруты и мебель 052, шесть конфликтов D3 V2. [CI](https://github.com/TearsDevil/shron/actions/runs/49730549644) · сборка, 46 тестов, восстановление, 320/390/402, переходы, нажатия, звук, 10 клиентов. [Снимки](https://github.com/TearsDevil/shron/actions/runs/49730549644/artifacts/16967539202). [Production](https://github.com/TearsDevil/shron/actions/runs/49730979149) · точный SHA, ready, бот, 7/7 SHA-256. Без проверки на физическом iPhone.

0.5.7 «Походная сумка» · #24 · 2461519cd2b49f4e89aef75b32af5c31d3556732 · Render dep-dch2k0lg1s2s73b4gr6g live 16.12.2026 06:06 UTC. D5, осмотр, восемь слотов и ларь. [CI](https://github.com/TearsDevil/shron/actions/runs/49731306196) · 46 тестов, сборка, восстановление, Chromium 320/390/402, 10 клиентов, звук. Проверены повтор, гонка, остаток, резерв, владелец, чужой предмет, нехватка материала и одновременная экипировка. [Снимки](https://github.com/TearsDevil/shron/actions/runs/49731306196/artifacts/16968960756). [Production](https://github.com/TearsDevil/shron/actions/runs/49731728100) · SHA, ready, бот, 5/5 SHA-256. iPhone не проверен.

0.5.8 «Люди у очага» · #26 · 63a5acf4277fbdfb417714bab583c32f63be3095 · Render dep-dch2mg0m7kps73bd3jn0 live 16.12.2026 06:11 UTC. Значки D6, список по макету C, состояние и вклад жителей. [CI](https://github.com/TearsDevil/shron/actions/runs/49732062870) · 46 тестов, сборка, восстановление, 320/390/402, звук. Все 10 подключений видны в общине, 8 соседей в избе у девятого, десятый в подвале. Выход и возврат без дубликатов. [Снимки](https://github.com/TearsDevil/shron/actions/runs/49732062870/artifacts/16968517544). [Production](https://github.com/TearsDevil/shron/actions/runs/49732507712) · SHA, ready, бот, 4/4 SHA-256. Без физического iPhone. Ходьба D6 остаётся прототипом.

0.5.9 «Ремесло и починка» · #28 · 8487a547ceb3c838c65fdc2fa44e16058587f9d1 · Render dep-dch2psivcj2c739n4p10 live 2026-12-16T06:18:57.022283Z. Вкладка ремонта, подбор рецепта, доступность, материалы, качество. Исправлен тест, закрывавший готовый рецепт. [CI](https://github.com/TearsDevil/shron/actions/runs/49733117978) · 46 тестов, сборка, восстановление, Chromium 320/390/402, изготовление дубины, звук, 10 клиентов. [Снимки](https://github.com/TearsDevil/shron/actions/runs/49733117978/artifacts/16969581334). [Production](https://github.com/TearsDevil/shron/actions/runs/49733557262) · SHA, ready, бот, 5/5 SHA-256. На физических устройствах не проверено.

0.5.10 «Карта восьми дорог» · #30 · 5c9187bc510c65f2ec32f8fb6a31caa2bd9d9f1f · Render dep-dch2scs0916s739p9olg live 16.12.2026 06:24:49 UTC. Выбор восьми направлений, опасность, припасы, снаряжение, ход путешествия и добыча.

[CI](https://github.com/TearsDevil/shron/actions/runs/49733876465) · 46 тестов, сборка, PostgreSQL, 320×568, 390×844 и 402×874. Проверены потеря сети на заставке, вход после восстановления с ограничением скорости, выбор 8 регионов, возврат в поход, отступление, звук и 10 подключений. [Снимки экранов](https://github.com/TearsDevil/shron/actions/runs/49733876465/artifacts/16969591309) · [Production](https://github.com/TearsDevil/shron/actions/runs/49734349502) · совпали SHA, версия баланса и приложения, готовность БД и Telegram, проверены 9/9 SHA-256 и выборка аудио. Всего с 0.5.5 опубликовано 50 производных с разными контрольными суммами. Физический iPhone не проверен.

0.5.11 · Изба · проходы и перекрытия D3 · кандидат от 5c9187bc510c65f2ec32f8fb6a31caa2bd9d9f1f. См. PR и журнал Render перед установкой.


0.5.11 · PR #32 · 263e4d5d75f5504e756e49cf3310e8cc9de039f8 · Render dep-dch3vqvlot8c739sdagg live 2026-12-16T07:39:52.738844Z

Изба D3. Границы по фактическому размещению мебели, балкам и опоре персонажей в плоскости 540×960. Закрытый люк проходим. Проверены 706 точек избы и 353 подвала, все пары ориентиров, отказ на границах и старые контрольные точки. [CI](https://github.com/TearsDevil/shron/actions/runs/49745094882) · 48 тестов, сборка, 320/390/402, 10 подключений, восстановление, звук. [Кадры](https://github.com/TearsDevil/shron/actions/runs/49745094882/artifacts/16974126577). При обновлении первая проверка получила тайм-аут, повторная прошла.

[Production](https://github.com/TearsDevil/shron/actions/runs/49745581724) · SHA, баланс, ready, Telegram и все SHA-256 сверены. Кандидат 3f8e59b03bc1cac6684a48f0a66c5ac16e3b9c60.


0.5.12 · PR #34 · 852db8af2d4b0226f38a64bc9f9bacd6c79678bf · Render dep-dch99f9ksfps738uktj0 live 2026-12-16T13:42:04.16116Z

Восемь атласов по четыре позы. Синхронный разворот вдоль маршрута и сохранение последнего направления. Движение и ожидание на одном изображении, без React-таймера на каждого жителя. Обувь D6 у Травницы, Рыбачки и Разведчицы. Исправлен конфликт старого CSS с анимацией героя.

[CI](https://github.com/TearsDevil/shron/actions/runs/49809576990) · 48 серверных тестов, сборка, авторизация, Chromium 320×568, 390×844, 402×874, звук, восстановление и десять клиентов. [Снимки](https://github.com/TearsDevil/shron/actions/runs/49809576990/artifacts/17005901806) · [Production](https://github.com/TearsDevil/shron/actions/runs/49810177009) · SHA, баланс, ready, Telegram и 8/8 SHA-256 сверены. При переключении два запроса превысили время ожидания, последующая проверка прошла. Кандидат 1e53ac4fd1ec748c1ff02be1d7c650ce3512f21b.


0.5.13 · PR #36 · 6b764964597ca4699a6348ba06de2d6313517a8c · Render dep-dch9veuc6qcc73c1jka0 live 2026-12-16T14:28:44Z. Кандидат e7ab75439abc5ac6e2f92ae25975b2bc64ccfd63.

[CI](https://github.com/TearsDevil/shron/actions/runs/49819049858) · 48 тестов, один warning, сборка, 320/390/402, D6, смена reduced motion, MP3, восстановление, два игрока и десять подключений. [Снимки CI](https://github.com/TearsDevil/shron/actions/runs/49819049858/artifacts/17010002371). [Production](https://github.com/TearsDevil/shron/actions/runs/49819750787) · при переключении четыре ответа старой версии, затем SHA, баланс, база, Telegram, JS, MP3 и контрольная сумма stride.png подтверждены. QA #37 закрыт без слияния.

Telegram iOS через видеоповтор 16 декабря. На 0.5.12 холодный старт занял более минуты, сворачивание и возврат успешны. На 0.5.13 проверены вход после обновления, полный экран, шаг, разворот, касания ларя, спуск и возврат, слышна музыка. Ларь теперь в одну колонку на телефоне. При первом открытии задержка иллюстраций ларя и фона мастерской, при повторном открытии ларь отрисован. Проверка без расходования предметов.
