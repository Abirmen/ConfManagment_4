# Транслятор учебного конфигурационного языка в XML (Вариант №2)

## 1. Общее описание

Инструмент командной строки для трансляции текстов на учебном конфигурационном языке
(вариант №2) в формат **XML**. Реализация использует только стандартную библиотеку
Python 3.9+ (`re`, `argparse`, `xml.etree.ElementTree`, `dataclasses`, `pathlib`) —
внешние зависимости и установка пакетов не требуются.

Входной текст принимается из **стандартного ввода** (`stdin`, UTF-8), готовый XML
выводится в **стандартный вывод** (`stdout`, UTF-8), диагностика ошибок — в
**стандартный поток ошибок** (`stderr`) с номером строки и столбца. Код возврата:
`0` — успешная трансляция, `1` — синтаксическая, семантическая или файловая ошибка.

### Поддерживаемый синтаксис входного языка (Вариант №2)

Символы языка сверены с изображением оригинала `2 вариант ДЗ КУ.pdf` (страницы 10–11),
а не с текстовым слоем PDF, который содержит артефакты OCR.

| Конструкция | Синтаксис | Пример |
| :--- | :--- | :--- |
| Однострочный комментарий | `-- <текст до конца строки>` | `-- Это однострочный комментарий` |
| Многострочный комментарий | `(comment ... )` | `(comment`<br>`Это многострочный`<br>`комментарий`<br>`)` |
| Целое число | `[+-]?([1-9][0-9]*\|0)` | `0`, `+17`, `-42` |
| Массив | `{ значение. значение. ... }` | `{ 1. 2. -3 }` |
| Словарь | `[ имя => значение, ... ]` | `[ port => 8080, host => @"api" ]` |
| Имя (идентификатор) | `[a-z][a-z0-9_]*` | `map_width`, `port2`, `a_b` |
| Строка | `@"..."` | `@"Это строка"` |
| Объявление константы | `var имя := значение;` | `var gravity := -980;` |
| Константное выражение (ОПЗ) | `\| <токены> \|` | `\|имя 1 +\|` |
| Операции и функции ОПЗ | `+`, `min()` | `\| a 1 + b min() \|` |

Ключевые свойства синтаксиса:

* объявления `var` вычисляются на этапе трансляции, сохраняются в таблице констант и
  **не попадают** в выходной XML — в XML выводятся только значения;
* значениями являются числа, строки, массивы и словари с произвольной вложенностью;
* массив разделяется точкой `.` (допускается завершающая точка), словарь — запятой
  `,` (допускается завершающая запятая), пары словаря записываются как `имя => значение`;
* в постфиксном выражении `| ... |` операндами служат числа, строки и имена ранее
  объявленных констант, оператор `+` складывает два верхних значения стека
  (два числа или две строки), функция `min()` возвращает меньшее из двух чисел;
* ссылка на константу внутри значения записывается как выражение `| имя |`.

> **Внимание.** На изображении страницы 11 объявление константы напечатано как
> `var имя := значение;` — с составным знаком `:=` (двоеточие и равно), поэтому
> транслятор принимает именно `:=`. Запись `var имя : значение;` считается
> синтаксической ошибкой.

### Формат выходного XML

* Корневой элемент — `<config>`; в нём последовательно перечисляются все верхние
  значения файла (объявления `var` в дерево не попадают).
* Число — `<number>...</number>`.
* Строка — `<string>...</string>`.
* Массив — `<array>...</array>` с вложенными элементами значений.
* Словарь — `<dict>...</dict>`; каждая пара оформляется элементом
  `<entry name="ключ">значение</entry>`, порядок ключей сохраняется.
* Документ начинается с декларации `<?xml version='1.0' encoding='utf-8'?>` и
  форматируется отступами по два пробела (`xml.etree.ElementTree.indent`).
* Спецсимволы (`<`, `>`, `&`, кавычки в атрибутах) экранируются средствами
  `xml.etree.ElementTree`, поэтому результат всегда является корректным XML.

Пример соответствия:

```text
[ port => 8080, tags => { @"api". @"v1" } ]
```

```xml
<config>
  <dict>
    <entry name="port">
      <number>8080</number>
    </entry>
    <entry name="tags">
      <array>
        <string>api</string>
        <string>v1</string>
      </array>
    </entry>
  </dict>
</config>
```

### Структура репозитория

```text
ConfManagment_4/
├── src/
│   ├── constants.py            # Константы языка, регулярные выражения, теги XML
│   ├── errors.py               # ConfigSyntaxError с координатами ошибки
│   ├── lexer.py                # Token и Lexer (лексер)
│   ├── parser.py               # Parser: разбор и вычисление констант
│   ├── xml_serializer.py       # Сериализация значений в XML
│   └── main.py                 # Точка входа CLI: stdin -> XML -> stdout
├── tests/
│   ├── comments_numbers_strings.cfg   # Комментарии, числа, строки
│   ├── arrays_dicts_nested.cfg        # Массивы, словари, вложенность
│   ├── constants_postfix.cfg          # Константы и постфиксные выражения
│   ├── err_undef_const.cfg            # Ошибка: необъявленная константа
│   ├── err_bad_name.cfg               # Ошибка: недопустимое имя
│   ├── err_bad_number.cfg             # Ошибка: ведущий ноль в числе
│   ├── err_no_semicolon.cfg           # Ошибка: пропущена точка с запятой
│   ├── err_unclosed_comment.cfg       # Ошибка: незакрытый комментарий
│   ├── err_array_syntax.cfg           # Ошибка: разделитель массива
│   ├── err_dict_syntax.cfg            # Ошибка: нет стрелки в словаре
│   ├── err_postfix_stack.cfg          # Ошибка: нехватка операндов
│   ├── game_config.cfg                # Пример 1: игровой уровень
│   ├── sensor_network.cfg             # Пример 2: сеть датчиков
│   ├── web_service.cfg                # Пример 3: веб-сервис
│   ├── setup_path.py                  # Подготовка путей импорта для тестов
│   ├── test_translator.py             # Модульные тесты транслятора
│   ├── test_compliance.py             # Авто-аудит правил оформления
│   ├── test_syntax.ps1                # Прогон конструкций через stdin
│   ├── test_errors.ps1                # Прогон файлов с ошибками
│   └── test_examples.ps1              # Прогон трёх предметных примеров
├── .gitignore
├── README.md
├── run.bat                     # Запуск всех проверок в Windows
└── run.sh                      # Запуск всех проверок в Linux / Git Bash
```

---

## 2. Описание всех функций, настроек и синтаксиса

### Аргументы командной строки

| Аргумент | Обязательность | Описание |
| :--- | :--- | :--- |
| *(без аргументов)* | Основной режим | Текст читается из `stdin` (UTF-8), XML печатается в `stdout` |
| `-i`, `--input <путь>` | Необязательный | Читать входной текст из файла (UTF-8 / UTF-8 с BOM) вместо `stdin` |
| `-h`, `--help` | Необязательный | Вывод справки с таблицей синтаксиса варианта 2 |

Коды завершения процесса:

* `0` — трансляция выполнена, XML выведен в `stdout`;
* `1` — синтаксическая, семантическая ошибка или ошибка чтения файла;
  диагностика выведена в `stderr` в формате
  `Ошибка: Строка <N>, столбец <M>: <текст>`.

### Модуль `src/constants.py`

Единая точка хранения всех именованных констант — магические числа в сравнениях
отсутствуют.

* `EXIT_SUCCESS = 0`, `EXIT_FAILURE = 1` — коды возврата процесса;
* `ZERO`, `ONE`, `TWO` — числовые константы для сравнений;
* `STDIO_ENCODING = "utf-8"`, `SOURCE_ENCODING = "utf-8-sig"` — кодировки потоков и файлов;
* `KIND_*` — типы токенов (`KIND_NAME`, `KIND_NUMBER`, `KIND_VAR`, `KIND_ASSIGN`, …);
* `OP_*` — теги операций постфиксной записи (`OP_NUMBER`, `OP_STRING`, `OP_REFERENCE`,
  `OP_PLUS`, `OP_MIN`);
* `KEYWORDS = {"var": KIND_VAR}` — таблица ключевых слов;
* `TWO_CHAR_TOKENS`, `ONE_CHAR_TOKENS` — таблицы `:=`, `=>` и односимвольных знаков;
* `NUMBER_RE`, `NAME_RE`, `BLOCK_COMMENT_START_RE` — регулярные выражения языка;
* `DIGITS`, `SIGN_CHARS`, `WHITESPACE_CHARS`, `ESCAPE_SEQUENCES` — символьные наборы;
* `XML_*` — имена тегов и атрибутов выходного документа, отступ и кодировка.

### Модуль `src/errors.py`

#### `ConfigSyntaxError(Exception)`
Единое исключение для лексических, синтаксических и семантических ошибок.

* `__init__(message, line, col)` — сохраняет текст и координаты, формируя сообщение;
* `format_message()` — возвращает строку `Строка N, столбец M: <текст>`.

### Модуль `src/lexer.py`

#### `Token` (frozen dataclass)
Поля `kind`, `value`, `line`, `col` — тип, исходный текст и позиция токена.

#### `Lexer`
* `__init__(text)` — сохраняет текст, устанавливает курсор в позицию `1:1`;
* `tokenize()` — возвращает список токенов, завершающийся `KIND_EOF`;
* `next_token()` — возвращает очередной токен, пропуская пробелы и комментарии;
* `_skip_ignored()` — цикл пропуска пробелов, `--` комментариев и блоков `(comment …)`;
* `_skip_whitespace()` — пропуск пробельных символов;
* `_starts_line_comment()`, `_skip_line_comment()` — распознавание и пропуск `--`;
* `_starts_block_comment()`, `_skip_block_comment()` — распознавание и пропуск
  `(comment … )` с учётом вложенных скобок и диагностикой незакрытого блока;
* `_read_number()` — чтение числа по шаблону `[+-]?([1-9][0-9]*|0)`;
* `_check_number_tail()` — запрет ведущих нулей и склейки числа с буквами;
* `_read_string()` — чтение строки `@"..."` с диагностикой незакрытой строки;
* `_read_string_char()`, `_read_escape()` — обработка escape-последовательностей
  `\"`, `\\`, `\n`, `\t`;
* `_read_identifier()` — чтение имени или ключевого слова `var`;
* `_read_operator()` — чтение многосимвольных (`:=`, `=>`) и односимвольных знаков;
* `_is_signed_number()`, `_peek()`, `_at_end()`, `_move()`, `_fail()`, `_make_token()` —
  вспомогательные методы работы с курсором и позициями.

### Модуль `src/parser.py`

#### `Parser`
Рекурсивный спуск с одновременным вычислением констант.

* `__init__(tokens)` — сохраняет токены, позицию и пустую таблицу констант;
* `parse()` — разбирает файл до `EOF` и возвращает список верхних значений;
* `_expect(kind, description)` — проверяет тип токена и переходит к следующему;
* `_unexpected(expected)` — формирует ошибку о неожиданном токене;
* `_parse_constant()` — разбирает `var имя := значение;` и сохраняет константу;
* `_declare(name, value)` — проверяет повторное объявление константы;
* `_parse_value()` — число, строка, массив, словарь или постфиксное выражение;
* `_parse_array()` — массив `{ значение. значение. }`, включая пустой и с точкой в конце;
* `_parse_dictionary()` — словарь `[ имя => значение, ... ]` с проверкой уникальности ключей;
* `_parse_postfix()` — сбор операций между `|` и вычисление результата;
* `_parse_operation()` — один операнд (`число`, `строка`, `имя`) или операция (`+`, `min()`);
* `_is_min_call()`, `_parse_minimum_call()` — распознавание и разбор `min()`;
* `_evaluate(operations, opening)` — вычисление на стеке и проверка остатка значений;
* `_run_operation()`, `_lookup()`, `_pop_pair()`, `_push_sum()`, `_push_minimum()` —
  операции стека, проверки типов и поиск констант.

### Модуль `src/xml_serializer.py`

* `build_xml(values)` — строит дерево, применяет `ET.indent` и возвращает текст
  с XML-декларацией;
* `append_value(parent, value)` — диспетчеризация значения по типу;
* `append_array(parent, items)` — добавляет `<array>` с вложенными элементами;
* `append_dictionary(parent, entries)` — добавляет `<dict>` с элементами
  `<entry name="...">`;
* `append_text(parent, tag, text)` — добавляет `<number>` или `<string>`.

### Модуль `src/main.py`

* `configure_stdio()` — переводит `stdin`, `stdout`, `stderr` в UTF-8;
* `read_source(path)` — читает текст из файла или из `stdin`, снимая BOM;
* `translate(text)` — лексер -> парсер -> сериализатор, возвращает XML-строку;
* `build_argument_parser()` — настраивает `argparse` (`-i/--input`, `-h/--help`);
* `main(argv=None)` — точка входа: печатает XML или ошибку и возвращает код 0/1.

### Тесты

* `tests/test_translator.py` — 40+ модульных тестов: лексер, парсер, постфиксные
  вычисления, XML-сериализация, CLI (`stdin` -> `stdout`), предметные примеры и
  файлы с ошибками;
* `tests/test_compliance.py` — авто-аудит репозитория по правилам
  `Ошибки.pdf`: структура, `Conventional Commits`, отсутствие артефактов,
  длина файлов и строк, длина и сложность функций, число аргументов,
  `docstring`, отсутствие `#`-комментариев, магические числа, имена PEP 8;
* `tests/test_syntax.ps1`, `tests/test_errors.ps1`, `tests/test_examples.ps1` —
  PowerShell-проверки, передающие `.cfg` в `stdin` транслятора.

---

## 3. Команды для сборки и запуска тестов

### Требования

Проект не требует сборки и установки зависимостей: достаточно **Python 3.9+**.
Проверка версии:

```powershell
python --version
```

Базовый запуск (текст подаётся в `stdin`, XML выводится в `stdout`):

```powershell
Get-Content -Raw tests\game_config.cfg | python src/main.py
```

Чтение из файла без конвейера:

```powershell
python src/main.py -i tests\game_config.cfg
```

### Запуск тестов в PowerShell

```powershell
python -m unittest discover -s tests -v
.\tests\test_syntax.ps1
.\tests\test_errors.ps1
.\tests\test_examples.ps1
.\run.bat
```

Если политика выполнения блокирует `.ps1`, используйте обход политики:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tests\test_syntax.ps1
```

Полный прогон одной командой в Windows:

```powershell
.\run.bat
```

### Запуск в Linux / Git Bash

```bash
chmod +x run.sh
./run.sh
```

`run.sh` прогоняет модульные тесты, конструкционные тесты, тесты диагностики,
предметные примеры и демонстрационный вывод в `stdout`. Если в системе доступен
`pwsh`, дополнительно запускаются PowerShell-скрипты; иначе те же проверки
выполняются прямым перенаправлением `stdin`.

### Что проверяет авто-аудит

| Правило | Проверка в `tests/test_compliance.py` |
| :--- | :--- |
| С1–С5 | наличие `README.md`, `.gitignore`, `src/`, `tests/`, `run.sh`, `run.bat` |
| С6 | все сообщения коммитов начинаются с `feat: ` |
| Г1–Г5 | в `git ls-files` нет архивов, бинарников, `__pycache__`, сборок и IDE-файлов |
| Р1 | файл не длиннее 1000 строк |
| Р2 | строка `.py` не длиннее 79 символов |
| Р6 | строка `.cfg`, `.ps1`, `.sh`, `.bat` не длиннее 120 символов |
| Ф1 | функция не длиннее 40 строк |
| А1 | у функции не больше 7 параметров |
| К1 | нет `#`-комментариев, у каждого модуля, класса и функции есть `docstring` |
| Ц1 | цикломатическая сложность функции не выше 10 |
| М1 | в сравнениях нет магических числовых литералов |
| И1 | имена в стиле PEP 8, нет `setUp`/`tearDown` |

---

## 4. Примеры использования

### Пример 1: конфигурация игрового уровня (`tests/game_config.cfg`)

Исходный файл:

```text
-- Пример 1: конфигурация игрового уровня (2D-платформер)
(comment
    Показаны все конструкции варианта 2: комментарии,
    числа, строки, массивы, словари, константы и
    постфиксные выражения с операциями + и min().
)

var tile_size := 32;
var map_width := 1920;
var map_height := 1080;
var level_count := 12;
var gravity := -980;
var max_fall_speed := -1200;
var soft_landing := | max_fall_speed 300 + |;
var difficulty_cap := | level_count 10 min() |;
var spawn_margin := | tile_size tile_size + |;

[
    title => @"Лунный форпост",
    engine => @"proprietary",
    version => @"1.4.2",
    world => [
        tile_size => | tile_size |,
        width => | map_width |,
        height => | map_height |,
        gravity => | gravity |,
        spawn_margin => | spawn_margin |
    ],
    physics => [
        max_fall_speed => | max_fall_speed |,
        soft_landing => | soft_landing |,
        collision_layers => { 1. 2. 4. 8 },
        sensor_mask => 2048
    ],
    difficulty => [
        max_level => | difficulty_cap |,
        curve => { 1. 2. 3. 5. 8 }
    ],
    levels => {
        [ name => @"Ангар", index => 1, spawn => { 96. 704 } ].
        [ name => @"Шахта", index => 2, spawn => { 480. 704 } ].
        [ name => @"Реактор", index => 3, spawn => { 864. 320 } ]
    },
    audio => [
        music_volume => 70,
        effects_volume => 85,
        tracks => { @"ambient". @"battle". @"victory" }
    ]
]
```

Команда запуска:

```powershell
Get-Content -Raw tests\game_config.cfg | python src/main.py
```

Результат в `stdout`:

```xml
<?xml version='1.0' encoding='utf-8'?>
<config>
  <dict>
    <entry name="title">
      <string>Лунный форпост</string>
    </entry>
    <entry name="engine">
      <string>proprietary</string>
    </entry>
    <entry name="version">
      <string>1.4.2</string>
    </entry>
    <entry name="world">
      <dict>
        <entry name="tile_size">
          <number>32</number>
        </entry>
        <entry name="width">
          <number>1920</number>
        </entry>
        <entry name="height">
          <number>1080</number>
        </entry>
        <entry name="gravity">
          <number>-980</number>
        </entry>
        <entry name="spawn_margin">
          <number>64</number>
        </entry>
      </dict>
    </entry>
    <entry name="physics">
      <dict>
        <entry name="max_fall_speed">
          <number>-1200</number>
        </entry>
        <entry name="soft_landing">
          <number>-900</number>
        </entry>
        <entry name="collision_layers">
          <array>
            <number>1</number>
            <number>2</number>
            <number>4</number>
            <number>8</number>
          </array>
        </entry>
        <entry name="sensor_mask">
          <number>2048</number>
        </entry>
      </dict>
    </entry>
    <entry name="difficulty">
      <dict>
        <entry name="max_level">
          <number>10</number>
        </entry>
        <entry name="curve">
          <array>
            <number>1</number>
            <number>2</number>
            <number>3</number>
            <number>5</number>
            <number>8</number>
          </array>
        </entry>
      </dict>
    </entry>
    <entry name="levels">
      <array>
        <dict>
          <entry name="name">
            <string>Ангар</string>
          </entry>
          <entry name="index">
            <number>1</number>
          </entry>
          <entry name="spawn">
            <array>
              <number>96</number>
              <number>704</number>
            </array>
          </entry>
        </dict>
        <dict>
          <entry name="name">
            <string>Шахта</string>
          </entry>
          <entry name="index">
            <number>2</number>
          </entry>
          <entry name="spawn">
            <array>
              <number>480</number>
              <number>704</number>
            </array>
          </entry>
        </dict>
        <dict>
          <entry name="name">
            <string>Реактор</string>
          </entry>
          <entry name="index">
            <number>3</number>
          </entry>
          <entry name="spawn">
            <array>
              <number>864</number>
              <number>320</number>
            </array>
          </entry>
        </dict>
      </array>
    </entry>
    <entry name="audio">
      <dict>
        <entry name="music_volume">
          <number>70</number>
        </entry>
        <entry name="effects_volume">
          <number>85</number>
        </entry>
        <entry name="tracks">
          <array>
            <string>ambient</string>
            <string>battle</string>
            <string>victory</string>
          </array>
        </entry>
      </dict>
    </entry>
  </dict>
</config>
```

### Пример 2: сеть промышленных датчиков (`tests/sensor_network.cfg`)

Исходный файл:

```text
-- Пример 2: сеть промышленных датчиков (IoT)
(comment
    Шлюзы, пороги, калибровки и телеметрия.
    Константы вычисляются на этапе трансляции.
)

var gateway_port := 5600;
var backup_port := | gateway_port 10 + |;
var poll_interval_ms := 250;
var offline_timeout := | poll_interval_ms 12 + |;
var cold_limit := -40;
var hot_limit := 85;
var safe_limit := | hot_limit 60 min() |;
var calibration_step := 3;

[
    cluster => @"cez_boiler_room",
    protocol => @"modbus_tcp",
    gateways => {
        [ host => @"10.20.0.11", port => | gateway_port | ].
        [ host => @"10.20.0.12", port => | backup_port | ]
    },
    polling => [
        interval_ms => | poll_interval_ms |,
        offline_timeout_ms => | offline_timeout |,
        retry_count => 3
    ],
    thresholds => [
        cold => | cold_limit |,
        hot => | hot_limit |,
        safe => | safe_limit |,
        emergency => { 95. 110. 125 }
    ],
    sensors => {
        [ code => @"t-b1", kind => @"temperature", zone => @"boiler", calibration => -2 ].
        [ code => @"t-c2", kind => @"temperature", zone => @"cooling", calibration => 1 ].
        [ code => @"p-m3", kind => @"pressure", zone => @"main", calibration => | calibration_step 2 + | ]
    },
    notifications => [
        channels => { @"email". @"sms". @"webhook" },
        endpoint => @"https://monitoring.example.com/api/v2/alerts",
        silent_hours => { 22. 23. 0. 6 }
    ]
]
```

Команда запуска:

```powershell
Get-Content -Raw tests\sensor_network.cfg | python src/main.py
```

Результат в `stdout`:

```xml
<?xml version='1.0' encoding='utf-8'?>
<config>
  <dict>
    <entry name="cluster">
      <string>cez_boiler_room</string>
    </entry>
    <entry name="protocol">
      <string>modbus_tcp</string>
    </entry>
    <entry name="gateways">
      <array>
        <dict>
          <entry name="host">
            <string>10.20.0.11</string>
          </entry>
          <entry name="port">
            <number>5600</number>
          </entry>
        </dict>
        <dict>
          <entry name="host">
            <string>10.20.0.12</string>
          </entry>
          <entry name="port">
            <number>5610</number>
          </entry>
        </dict>
      </array>
    </entry>
    <entry name="polling">
      <dict>
        <entry name="interval_ms">
          <number>250</number>
        </entry>
        <entry name="offline_timeout_ms">
          <number>262</number>
        </entry>
        <entry name="retry_count">
          <number>3</number>
        </entry>
      </dict>
    </entry>
    <entry name="thresholds">
      <dict>
        <entry name="cold">
          <number>-40</number>
        </entry>
        <entry name="hot">
          <number>85</number>
        </entry>
        <entry name="safe">
          <number>60</number>
        </entry>
        <entry name="emergency">
          <array>
            <number>95</number>
            <number>110</number>
            <number>125</number>
          </array>
        </entry>
      </dict>
    </entry>
    <entry name="sensors">
      <array>
        <dict>
          <entry name="code">
            <string>t-b1</string>
          </entry>
          <entry name="kind">
            <string>temperature</string>
          </entry>
          <entry name="zone">
            <string>boiler</string>
          </entry>
          <entry name="calibration">
            <number>-2</number>
          </entry>
        </dict>
        <dict>
          <entry name="code">
            <string>t-c2</string>
          </entry>
          <entry name="kind">
            <string>temperature</string>
          </entry>
          <entry name="zone">
            <string>cooling</string>
          </entry>
          <entry name="calibration">
            <number>1</number>
          </entry>
        </dict>
        <dict>
          <entry name="code">
            <string>p-m3</string>
          </entry>
          <entry name="kind">
            <string>pressure</string>
          </entry>
          <entry name="zone">
            <string>main</string>
          </entry>
          <entry name="calibration">
            <number>5</number>
          </entry>
        </dict>
      </array>
    </entry>
    <entry name="notifications">
      <dict>
        <entry name="channels">
          <array>
            <string>email</string>
            <string>sms</string>
            <string>webhook</string>
          </array>
        </entry>
        <entry name="endpoint">
          <string>https://monitoring.example.com/api/v2/alerts</string>
        </entry>
        <entry name="silent_hours">
          <array>
            <number>22</number>
            <number>23</number>
            <number>0</number>
            <number>6</number>
          </array>
        </entry>
      </dict>
    </entry>
  </dict>
</config>
```

### Пример 3: конфигурация веб-сервиса (`tests/web_service.cfg`)

Исходный файл:

```text
-- Пример 3: конфигурация веб-сервиса и API-кластера
(comment
    Порты, таймауты, пул воркеров, маршруты и лимиты
    для кластера приложений.
)

var base_port := 8080;
var metrics_port := | base_port 1000 + |;
var workers_per_node := 8;
var node_count := 4;
var request_timeout_ms := 2500;
var keepalive_timeout_ms := | request_timeout_ms 500 + |;
var queue_limit := 512;
var queue_cap := | queue_limit 256 min() |;

[
    service => @"orders-api",
    environment => @"production",
    listen => [
        http_port => | base_port |,
        admin_port => | metrics_port |,
        protocol => @"https"
    ],
    limits => [
        request_timeout_ms => | request_timeout_ms |,
        keepalive_timeout_ms => | keepalive_timeout_ms |,
        max_connections => 4096,
        queue_cap => | queue_cap |
    ],
    pool => [
        nodes => | node_count |,
        workers_per_node => | workers_per_node |,
        queue => { 128. 256. 512 }
    ],
    routes => {
        [ path => @"/api/v1/orders", method => @"GET", auth => 1 ].
        [ path => @"/api/v1/orders", method => @"POST", auth => 1 ].
        [ path => @"/healthz", method => @"GET", auth => 0 ]
    },
    cache => [
        enabled => 1,
        ttl_seconds => 300,
        backends => { @"redis-a". @"redis-b" }
    ],
    logging => [
        level => @"info",
        sinks => { @"stdout". @"syslog". @"/var/log/orders.log" }
    ]
]
```

Команда запуска:

```powershell
Get-Content -Raw tests\web_service.cfg | python src/main.py
```

Результат в `stdout`:

```xml
<?xml version='1.0' encoding='utf-8'?>
<config>
  <dict>
    <entry name="service">
      <string>orders-api</string>
    </entry>
    <entry name="environment">
      <string>production</string>
    </entry>
    <entry name="listen">
      <dict>
        <entry name="http_port">
          <number>8080</number>
        </entry>
        <entry name="admin_port">
          <number>9080</number>
        </entry>
        <entry name="protocol">
          <string>https</string>
        </entry>
      </dict>
    </entry>
    <entry name="limits">
      <dict>
        <entry name="request_timeout_ms">
          <number>2500</number>
        </entry>
        <entry name="keepalive_timeout_ms">
          <number>3000</number>
        </entry>
        <entry name="max_connections">
          <number>4096</number>
        </entry>
        <entry name="queue_cap">
          <number>256</number>
        </entry>
      </dict>
    </entry>
    <entry name="pool">
      <dict>
        <entry name="nodes">
          <number>4</number>
        </entry>
        <entry name="workers_per_node">
          <number>8</number>
        </entry>
        <entry name="queue">
          <array>
            <number>128</number>
            <number>256</number>
            <number>512</number>
          </array>
        </entry>
      </dict>
    </entry>
    <entry name="routes">
      <array>
        <dict>
          <entry name="path">
            <string>/api/v1/orders</string>
          </entry>
          <entry name="method">
            <string>GET</string>
          </entry>
          <entry name="auth">
            <number>1</number>
          </entry>
        </dict>
        <dict>
          <entry name="path">
            <string>/api/v1/orders</string>
          </entry>
          <entry name="method">
            <string>POST</string>
          </entry>
          <entry name="auth">
            <number>1</number>
          </entry>
        </dict>
        <dict>
          <entry name="path">
            <string>/healthz</string>
          </entry>
          <entry name="method">
            <string>GET</string>
          </entry>
          <entry name="auth">
            <number>0</number>
          </entry>
        </dict>
      </array>
    </entry>
    <entry name="cache">
      <dict>
        <entry name="enabled">
          <number>1</number>
        </entry>
        <entry name="ttl_seconds">
          <number>300</number>
        </entry>
        <entry name="backends">
          <array>
            <string>redis-a</string>
            <string>redis-b</string>
          </array>
        </entry>
      </dict>
    </entry>
    <entry name="logging">
      <dict>
        <entry name="level">
          <string>info</string>
        </entry>
        <entry name="sinks">
          <array>
            <string>stdout</string>
            <string>syslog</string>
            <string>/var/log/orders.log</string>
          </array>
        </entry>
      </dict>
    </entry>
  </dict>
</config>
```

### Пример 4: диагностика синтаксической ошибки

Файл `tests/err_no_semicolon.cfg`:

```text
-- Пропущена точка с запятой после объявления константы
var port := 8080
```

Команда запуска и результат:

```powershell
Get-Content -Raw tests\err_no_semicolon.cfg | python src/main.py
```

Вывод в `stderr` (код возврата `1`, `stdout` пуст):

```text
Ошибка: Строка 4, столбец 1: Ожидалось ';', получено конец файла
```

Другие диагностические сообщения:

```text
Ошибка: Строка 2, столбец 16: Необъявленная константа 'missing_value'
Ошибка: Строка 2, столбец 5: Имя должно начинаться со строчной латинской буквы
Ошибка: Строка 2, столбец 14: Число не должно содержать ведущих нулей
Ошибка: Строка 2, столбец 1: Незакрытый многострочный комментарий
Ошибка: Строка 2, столбец 4: Ожидалось '.' или '}', получено ','
Ошибка: Строка 2, столбец 8: Ожидалось '=>', получено '8080'
Ошибка: Строка 2, столбец 19: Недостаточно операндов в выражении
```

---

## Приложение. Публикация на GitHub

Пошаговая инструкция для PowerShell:

```powershell
cd <путь_к_репозиторию>
git config user.name
git config user.email
```

Создайте на <https://github.com/new> **пустой** репозиторий `ConfManagment_4`
(без README, `.gitignore` и лицензии), затем выполните:

```powershell
git remote add origin https://github.com/Abirmen/ConfManagment_4.git
git push -u origin main
```

При запросе пароля используйте Personal Access Token со scope `repo`.
Проверка результата: `git status`, `git log --oneline`, `git ls-files`.
