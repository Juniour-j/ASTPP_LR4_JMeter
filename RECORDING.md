# Як записано сценарій рекордером і зроблено з нього план тесту

ЛР4, варіант 2, https://amath.lp.edu.ua/. JMeter 5.6.3, браузер Firefox.
Результат — план `amath_test.jmx`, зібраний із власного запису (`recorded_raw.jmx`).

---

## Частина 0. Підготовка

1. Встановити Firefox. Запис іде через нього, а Chrome лишається для звичайної роботи:
   поки увімкнено проксі, браузер без JMeter нічого не відкриває.
2. Запустити `open-in-jmeter.bat`. **Консольне вікно не закривати**: разом із ним закриється JMeter.

## Частина 1. План із шаблону Recording

1. **Templates** на панелі (або File → Templates…) → шаблон **Recording** → **Create**.
2. У параметрах шаблону: хост `amath.lp.edu.ua` (без `https://`), схема `https` → **Create**.
3. Шаблон створює:
   - **User Defined Variables** — змінні `host` і `scheme`;
   - **HTTP Request Defaults** — `${scheme}` і `${host}` для всіх запитів;
   - **HTTP Cookie Manager** — cookies користувача;
   - **Thread Group** → **Recording Controller** — сюди рекордер складає запити;
   - **View Results Tree** — журнал запитів і відповідей;
   - **HTTP(S) Test Script Recorder** — сам рекордер. У шаблоні він сірий (вимкнений):
     правою кнопкою → **Enable**.

## Частина 2. Налаштування рекордера

Вкладка **Test Plan Creation**:

- **Port**: `8888`;
- **Target Controller**: `Test Plan > Thread Group > Recording Controller`;
- **Grouping**: `Put each group in a new transaction controller` — кожна сторінка в окремій групі;
- **Capture HTTP Headers** — увімкнено;
- **Create new transaction after request (ms)**: `3000` — пауза понад 3 с починає нову сторінку;
- **Follow Redirects** — **зняти**. Посилання меню на сайті без `/` в кінці, і сервер відповідає 308.
  Браузер робить два запити, обидва записуються. З Follow Redirects JMeter під час тесту
  сам пішов би за переадресацією, а потім ще раз надіслав записаний другий запит.

Вкладка **Requests Filtering**:

- у **URL Patterns to Exclude** шаблон уже має рядок з картинками, CSS і JS — **видалити його**:
  браузер ці файли завантажує, і без них навантаження було б меншим, ніж від живого відвідувача;
- у **URL Patterns to Include** → **Add** → `.*amath\.lp\.edu\.ua.*` — лише сайт кафедри,
  без телеметрії Firefox і чужих сайтів.

## Частина 3. Старт рекордера і сертифікат

1. **Start**. JMeter створює сертифікат `ApacheJMeterTemporaryRootCA.crt` у папці `bin` → OK.
   JMeter стає посередником між браузером і сайтом. Щоб читати HTTPS, він підставляє свій
   сертифікат, і браузер має йому довіряти. **Сертифікат діє 7 днів**; після цього Start
   створить новий, і його треба заново імпортувати.
2. Перевірити, що проксі слухає порт: `netstat -an | findstr 8888` → рядок з `LISTENING`.
3. Firefox → Налаштування → «проксі» → **Параметри мережі** → **Налаштувати…** →
   ручне налаштування: HTTP-проксі `127.0.0.1`, порт `8888`, галочка «Також використовувати
   цей проксі для HTTPS».
4. Firefox → Налаштування → «сертифікат» → **Переглянути сертифікати…** → **Центри сертифікації** →
   **Імпортувати…** → `bin\ApacheJMeterTemporaryRootCA.crt` → галочка
   «Довіряти цьому CA ідентифікацію вебсайтів».
   У сховище Windows сертифікат **не** встановлювати: тоді йому довіряли б усі програми.

## Частина 4. Запис

Перед записом **закрити Firefox повністю і очистити кеш** (Ctrl + Shift + Del → кеш).
Картинки сайту кешуються на 5 хвилин (`max-age=300`), і без очищення вони не потрапили б у запис.
Записувати в **приватному вікні** (Ctrl + Shift + P).

Після кожного кроку дочекатися повного завантаження і почекати ще близько 5 с:

| Крок | Дія |
|---|---|
| 1 | `https://amath.lp.edu.ua/ua/` → Enter |
| 2 | прокрутити головну до новин |
| 3 | відкрити першу новину |
| 4 | меню **Кафедра** → **Про кафедру** |
| 5 | меню **Викладачі** |
| 6 | **Освітні програми** |
| 7 | **Вступ** |

Потім у JMeter **Stop** і одразу **File → Save Test Plan as** → `recorded_raw.jmx`.
У Firefox повернути **Без проксі**.

Запис вийшов з третьої спроби: у першій стояв Follow Redirects (переадресації дублювались),
у другій кеш Firefox не був очищений (картинок не було). Третій запис — 192 запити у 7 групах:

| Група | Запитів |
|---|---|
| 01 Головна | 77 |
| 02 Прокрутка до новин | 12 |
| 03 Новина | 13 |
| 04 Про кафедру | 2 |
| 05 Викладачі | 77 |
| 06 Освітні програми | 7 |
| 07 Вступ | 4 |

Група «Прокрутка до новин» — це запити, які Next.js сам робить під час прокрутки
(попереднє завантаження посилань на новини).

## Частина 5. Запис → план тесту

1. **Назви сторінок** 01–07 (поле Name у кожного Transaction Controller).
   **Generate parent sample** і **Include duration of timer** — зняті.
2. **Think time.** Правою на **першому запиті** сторінки → Add → Timer → **Uniform Random Timer**:
   Random Delay Maximum `3000`, Constant Delay Offset `2000`, назва `Think time 2–5 с`.
   Скопіювати в перший запит кожної з 7 сторінок.
   Таймер діє на запити свого рівня і нижче. На рівні Transaction Controller він ставив би
   паузу перед кожним із 77 запитів сторінки, а вкладений у перший запит — один раз перед сторінкою.
3. **Перевірка.** Правою на першому запиті `01 Головна` (`/ua/`) → Add → Assertions →
   **Response Assertion**: Text Response, Substring, шаблон `Кафедра прикладної математики`,
   повідомлення `На головній сторінці немає назви кафедри`.
   Інші запити перевіряються за статус-кодом: успішні 200–399, тому 304 і 308 — не помилки.
4. **Thread Group**:
   - Action after a Sampler error: **Continue**;
   - Number of Threads: `${__P(users,1)}`;
   - Ramp-up period: `${__P(rampup,1)}`;
   - Loop Count: **Infinite**;
   - **Same user on each iteration** — залишити (між колами зберігаються cookies і кеш);
   - **Specify Thread lifetime** → Duration: `${__P(duration,60)}`.

   `__P(users,1)` — взяти властивість `users` з командного рядка (`-Jusers=50`), а без неї — 1.
5. **HTTP Cache Manager** (правою на Thread Group → Add → Config Element) — **усі галочки зняті**.
   `Use Cache-Control/Expires header` вимкнено через API сайту: воно віддає лише `ETag`,
   і з цією галочкою JMeter 5.6.3 вважає таку відповідь свіжою на рік і більше не питає сервер.
   Браузер щоразу перепитує й отримує 304; без галочки JMeter робить так само (`If-None-Match`).
6. **HTTP Request Defaults** → **Advanced**: Implementation **HttpClient4**,
   Timeouts Connect `10000`, Response `30000` мс.
7. **View Results Tree** — очистити поле Filename (`recording.xml`), інакше під навантаженням
   JMeter писав би на диск кожну відповідь.
8. **Validate** (правою на Thread Group): 1 користувач, 1 коло, без пауз → 192 запити, усі зелені.
9. **File → Save Test Plan as** → `amath_test.jmx`.

Остаточне дерево:

```
Test Plan
├─ User Defined Variables (host, scheme)
├─ HTTP Request Defaults
├─ HTTP Cookie Manager
├─ Thread Group  (${__P(users,1)}, ${__P(rampup,1)}, ${__P(duration,60)})
│  ├─ Recording Controller
│  │  ├─ 01 Головна            (перший запит: Think time + Response Assertion)
│  │  ├─ 02 Прокрутка до новин (перший запит: Think time)
│  │  ├─ …
│  │  └─ 07 Вступ
│  └─ HTTP Cache Manager
├─ View Results Tree
└─ HTTP(S) Test Script Recorder
```

## Частина 6. Навантаження з командного рядка

GUI лише для створення й налагодження плану, навантаження — з консолі. JMeter закрити.

1. `run-smoke.bat` — 1 користувач, 40 с. Результат: 261 запит, 0 невдалих.
2. `run-all.bat` — чотири рівні по черзі з паузою 30 с, кожен з окремим HTML-звітом:

| Рівень | -Jusers | -Jrampup | -Jduration | Результат |
|---|---|---|---|---|
| базовий (baseline) | 1 | 1 | 90 | `results\u01.jtl`, `results\u01_html\` |
| легкий | 10 | 20 | 150 | `results\u10…` |
| середній | 25 | 40 | 180 | `results\u25…` |
| високий | 50 | 60 | 180 | `results\u50…` |

Вручну, рівень 50:

```
cd /d C:\Users\Nazar\source\repos\lab4
C:\apache-jmeter-5.6.3\apache-jmeter-5.6.3\bin\jmeter.bat -n -t amath_test.jmx -Jusers=50 -Jrampup=60 -Jduration=180 -l results\u50.jtl -e -o results\u50_html
```

## Якщо щось не так

| Що видно | Що зробити |
|---|---|
| Firefox: «Ваше з'єднання не захищене» | сертифікат не імпортовано у Firefox або без галочки «Довіряти…» |
| Firefox нічого не відкриває | рекордер не запущено (Start) або не той порт |
| `netstat` нічого не показує | рекордер не стартував; ще раз Start |
| У Recording Controller порожньо | Target Controller не Recording Controller або немає Include-шаблону |
| У записі немає картинок | Firefox узяв їх з кешу: закрити Firefox, очистити кеш, записати знову |
| Переадресація 308 і її ціль записались двічі | у рекордері стоїть Follow Redirects: зняти і записати знову |
| Минуло 7 днів, запис не працює | сертифікат прострочено: Start → імпортувати новий |
