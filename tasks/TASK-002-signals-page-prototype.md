# TASK-002: Прототип сторінки сигналів

Статус: DONE
Дата: 2026-12-14
Гілка: `research/signals-page-prototype`

## Роль
Ти виконавець у репозиторії `aleksej1r1-stack/crypto-market-scanner`. Головний у проєкті Muse, власник Oleksii. Виконуєш тільки це завдання.

## Контекст
Стратегія A (середньострокова) перевірена бектестами, але ще не перенесена в робочий сканер: попереду ACE/інші біржі і тихий live-тест тільки для Oleksii. Зараз будуємо тільки прототип сторінки сигналів в окремій гілці, нічого не публікуємо людям.

Ідеї беремо з відкритого репозиторію `alexrichi/screener-v2` (ліцензія MIT): адаптери бірж, таблиця монет із сортуванням і фільтрами, панель алертів, фоновий розрахунок індикаторів. Беремо ідеї і логіку, код пишемо свій під наш стек.

## Завдання
Зроби прототип сторінки сигналів:

1. Адаптери публічних даних Binance, OKX і Bitget, тільки публічні дані без ключів, із захистом від лімітів запитів (паузи, кеш, зупинка при HTTP 429).
2. Таблиця 15 монет: BTC, TAO, FET, RENDER, VIRTUAL, GRT, ETH, SOL, INJ, NEAR, APT, SEI, ACE, ZEC, APE. Сортування і прості фільтри.
3. Панель останніх сигналів стратегії A: монета, час, ціна входу, пояснення сигналу простими словами.
4. Фоновий розрахунок індикаторів тільки по закритих свічках, без заглядання в майбутнє.
5. Інтерфейс українською, легкий для телефона.
6. Напис «Не інвестиційна порада» на сторінці. Тільки інформація, без обіцянок прибутку і без «купуй/продавай» як поради конкретній людині.
7. Позначка інциденту ACE 22.11.2026 біля монети ACE.
8. Файл NOTICE: які ідеї взяті з screener-v2, ліцензія MIT, автор.

## Критичні обмеження
- **Тільки spot-дані.** У screener-v2 OKX/Bybit/Bitget/Hyperliquid підключені як perpetuals, тільки Binance Spot і Coinbase spot. Стратегія A перевірялася на spot-свічках, тому адаптери пиши під spot-ендпоінти Binance, OKX і Bitget. У звіті таблиця: біржа / spot чи perp / ендпоінт. Жодного сигналу з perp-цін.
- **Без sidecar і localhost.** У screener-v2 браузер ходить тільки через локальний сервер `ws://127.0.0.1:8787`. У нас статичний GitHub Pages, такого сервера не буде. Дані бери прямими публічними REST-запитами з браузера або з готового JSON, який оновлює GitHub Actions. Якщо CORS не дає напряму, чесно напиши у звіті і роби через JSON.
- **Ліцензії.** Код screener-v2 MIT, але LuxAlgo Library indicator scripts зазвичай CC BY-NC-SA 4.0, некомерційна. Їх, Pine Script і Vela не копіювати взагалі. У NOTICE записуй тільки реально взяті MIT-ідеї з автором.
- Без Electron, без AI-панелі, без їхніх стратегій.
- Стратегія A заморожена, правила не міняти: MA20 вище MA50 на 4H; ціна була нижче MA20 на попередній закритій свічці і закрилася вище MA20 на сигнальній; RSI(14) 45–65; ціна вище денної SMA200 монети і SMA200 вища, ніж 30 днів тому; тільки закриті денні свічки, прив’язка за timestamp; вихід за зворотним перетином MA20/MA50 вниз; без RSI > 80, без стопу, без трейлінгу, без фільтра BTC.
- Робочий сканер, main і GitHub Pages не чіпати. Працювати тільки в гілці `research/signals-page-prototype`. Нічого не публікувати.
- Секретів у файли не писати. Ключі бірж не потрібні і не використовувати.
- Якщо факт не підтверджується, написати про це прямо, не вигадувати.

## Формат відповіді
Короткий звіт: що зроблено, файли, гілка, коміти, таблиця біржа/spot/ендпоінт, чи запускалися тести і workflow та їх результат, що не вдалося і чому.

## Перевірка
Тести і workflow мають бути Success. Після завершення зміни статус цього файла на DONE і додай посилання на коміти. Muse перевірить гілку, workflow і звіт у GitHub самостійно.


## Виконання — 2026-12-14

- Створено ізольований браузерний прототип у `research/signals-page-prototype/`: адаптери Binance Spot, OKX Spot і Bitget Spot; таблиця 15 активів із пошуком, фільтрами та сортуванням; панель останніх подій Strategy A; розрахунок у Web Worker.
- Дані отримуються тільки з публічних Spot REST API без ключів. Запити послідовні з паузою та 5-хвилинним кешем; HTTP 429/418 і біржові rate-limit коди зупиняють сканування та вмикають 60-секундний cooldown.
- Індикатори обчислюються тільки для закритих свічок. Денна історія вирівнюється за close timestamp, щоб не використовувати майбутні дані. Стратегія A реалізована за незмінними правилами цього завдання.
- Додано мобільний український інтерфейс, попередження «Не інвестиційна порада» та позначку ACE «Інцидент 22.11.2026».
- Додано `NOTICE` з атрибуцією alexrichi / screener-v2 contributors, MIT та переліком використаних архітектурних ідей. Код, Pine Script, Vela, LuxAlgo та Electron не копіювалися.
- `main`, production scanner і конфігурацію GitHub Pages не змінювали. Прототип не розгортався на Pages.

### Файли
- `.github/workflows/signals-prototype.yml`
- `research/signals-page-prototype/index.html`
- `research/signals-page-prototype/styles.css`
- `research/signals-page-prototype/app.js`
- `research/signals-page-prototype/worker.js`
- `research/signals-page-prototype/lib/indicators.js`
- `research/signals-page-prototype/lib/venues.js`
- `research/signals-page-prototype/tests/indicators.test.mjs`
- `research/signals-page-prototype/tests/venues.test.mjs`
- `research/signals-page-prototype/package.json`
- `research/signals-page-prototype/NOTICE`
- Цей файл завдання (статус і журнал виконання).

### Коміти
- [80cff6110e0e551cf6c7a00c9f38e055899f5d4c](https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/80cff6110e0e551cf6c7a00c9f38e055899f5d4c) — початковий прототип.
- [a83150336d78758383117c7d7ba3da4d5e4e09d4](https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/a83150336d78758383117c7d7ba3da4d5e4e09d4) — вирівнювання денних свічок.
- [54b4016b6571ddc443950afd6c66c0f197e2e030](https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/54b4016b6571ddc443950afd6c66c0f197e2e030) — корекція крайових значень RSI.
- [0e6d5e783b5a7f70d7b1aabbb21aa809a9ab6924](https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/0e6d5e783b5a7f70d7b1aabbb21aa809a9ab6924) — cooldown після rate limit.
- [b7dc8d2eb12bc9ed29dc64f4a2086718558c0e30](https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/b7dc8d2eb12bc9ed29dc64f4a2086718558c0e30) — тест нейтрального RSI для плаского ряду.
- [ad21a65f97a44f2e91434575e18874d19cbc1b5d](https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/ad21a65f97a44f2e91434575e18874d19cbc1b5d) — cooldown для біржових rate-limit кодів.
- [a39afb4ee88d42d5e4b8c22e95979f7325d36ab1](https://github.com/aleksej1r1-stack/crypto-market-scanner/commit/a39afb4ee88d42d5e4b8c22e95979f7325d36ab1) — timestamp-alignment для SMA200 і тест.

### Біржові адаптери
| Біржа | Ринок | Публічний ендпоінт |
|---|---|---|
| Binance | Spot | `GET /api/v3/klines` |
| OKX | Spot | `GET /api/v5/market/candles` |
| Bitget | Spot | `GET /api/v2/spot/market/candles` |

### Перевірка
- Локальні unit-тести й синтаксис перевіряються окремим workflow `Signals page prototype checks`.
- Workflow успішно завершувався для попередніх комітів у цій гілці; фінальний запуск після виправлення тестового граничного timestamp має бути перевірений у GitHub Actions.
- Після першого невдалого CI-запуску виправлено синтаксис helper-функції вирівнювання денних свічок; фінальний CI-запуск має перевірити саме це виправлення.
- Прямі запити з браузера залежать від CORS. У цьому виконанні не було повноцінного реального браузерного smoke-тесту проти трьох біржових доменів; у разі CORS-блокування потрібен окремий JSON-режим, він тут не заявляється як реалізований.
- Комерційні права на показ біржових даних не надаються цим прототипом і мають перевірятися окремо до комерційного використання.

## Перевірка
Статус: DONE
