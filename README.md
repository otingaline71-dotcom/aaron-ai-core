# ⚡ Aaron AI Core v6.1 — Free Edition

**Бесплатный кроссплатформенный мультимодальный десктоп-ассистент** с пулом бесплатных LLM API из
[VortexCode](https://github.com/otingaline71-dotcom/vortex-code), локальными Qwen-моделями и
**50-нейронным `NeuralGraft`**, который активируется сразу после скачивания модели.

> Никаких подписок, тарифов, PRO/ULTRA и встроенных секретных ключей. Только бесплатные API,
> локальные модели и открытый код. Лицензия — **MIT**.

---

## ✨ Что нового в v6.1

- **Удалены подписки и тройной консилиум (Shadow Council).** Все функции доступны сразу.
- **Бесплатный пул API VortexCode** — 29 узлов: Groq, Google Gemini, OpenRouter, Cerebras, Mistral,
  Z.AI, Cohere, NVIDIA NIM, GitHub Models + zero-auth провайдеры (Kilo Code, OVHcloud, LLM7.io,
  Pollinations). Автоматический failover, circuit breaker, ротация ключей.
- **50 нейронов после скачивания модели.** Создаётся специальный файл
  `…/models/<model>.neurons.py` с 50 нейронами; он импортируется и работает как synaptic graft:
  подстраивает локальную модель под пользователя (Hebbian-обучение, память предпочтений).
  Веса GGUF не изменяются — graft работает на уровне инференса.
- **VortexCode CLI из GitHub** — устанавливается в AppData portable ZIP-архивом (без git).
- **Кнопка «Скачать / установить»** спрашивает ОС/версию и подбирает команды; AI из пула VortexCode
  адаптирует команды под выбранную систему, все команды проходят allow-list проверку.
- **Tools Center** — единый центр: система, установщик, CLI, 50 нейронов, пул API, логи и консоль.
- **Кроссплатформенность:** Windows 7/8/8.1/10/11, Linux 5.x+, macOS.
- **Нативное C++ ядро** `.dll/.so/.dylib` для быстрого поиска по векторной памяти.
- **GitHub-ссылка** в интерфейсе, настройках и Tools Center.
- Удалён встроенный троичный ключ OpenRouter и все платёжные URL — репозиторий безопасен для GitHub.

---

## 🗂 Структура проекта

```text
app.py                        # современная точка входа (free edition)
install.py                    # кроссплатформенный установщик (спрашивает ОС/версию)
START_AARON_AI.sh/.cmd        # запуск на Linux/macOS и Windows
start.command                 # двойной клик на macOS
aaron_ai/                     # современное приложение
  core/
    free_llm_router.py        # пул бесплатных LLM API (адаптирован из VortexCode, MIT)
    neural_graft.py           # 50-нейронный synaptic graft + генерация neuron pack
    native_bridge.py          # ctypes-мост к C++ ядру
    ai_engine.py              # облачный/локальный/оффлайн режимы
  services/
    system_probe.py           # определение ОС, версии Windows, ядра Linux, macOS
    installer.py              # адаптивные команды, portable ZIP, AI-подбор, allow-list
    model_downloader.py       # GGUF-загрузчик + автоактивация 50 нейронов
  integrations/vortex_cli.py  # установка/запуск VortexCode CLI + lite free-LLM CLI
  ui/
    tools_center.py           # Tools Center
    app_window.py             # современный интерфейс
native/                       # C++17 ускоритель + build_native.py
colab/                        # Google Colab сервер Huihui-ai + README_COLAB.md
legacy/                       # старый полный интерфейс (без подписок и консилиума)
aaron_ai_core.py              # совместимый вход в legacy-версию
tests/                        # тесты новых модулей
```

---

## 🚀 Установка

### Windows 10/11

```bat
git clone https://github.com/otingaline71-dotcom/vortex-code.git
cd vortex-code
START_AARON_AI.cmd
```

### Windows 7 / 8 / 8.1

1. Установите **Python 3.8** (последняя официальная версия для Windows 7).
2. Запустите `install.py` — установщик спросит версию Windows, создаст `.venv`,
   поставит зависимости и предложит **lite-режим Vortex CLI** (совместим с Python 3.8).
3. Локальные GGUF-модели лучше запускать через **Ollama** (llama-cpp-python на Win7 не собирается).

```bat
python install.py
START_AARON_AI.cmd
```

### Linux (ядро 5.x+)

```bash
git clone https://github.com/otingaline71-dotcom/vortex-code.git
cd vortex-code
chmod +x START_AARON_AI.sh start.command
./START_AARON_AI.sh
```

Если venv недоступен: `sudo apt install python3-venv` (Debian/Ubuntu) или аналог для вашего дистрибутива.

### macOS

```bash
git clone https://github.com/otingaline71-dotcom/vortex-code.git
cd vortex-code
chmod +x start.command
./start.command
```

### Ручная установка

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install --no-build-isolation --no-deps -e .
python native/build_native.py      # необязательно: C++ ускоритель
python -m aaron_ai.main
```

---

## 📦 Один бинарник (без установки Python)

В репозитории есть готовый сборочный скрипт, который упаковывает **всё** (Python, GUI,
бесплатный пул API, 50 нейронов, Tools Center, установщик Vortex CLI) в один файл:

```bash
./build_binary.sh          # Linux  → dist/AaronAICore (ELF, ~59 МБ)
```

```bat
build_exe.cmd              :: Windows → dist\AaronAICore.exe
```

```bash
./build_macos.command      # macOS  → dist/Aaron AI Core.app
```

> PyInstaller не умеет кросс-компиляцию: `exe` собирается на Windows, `.app` — на macOS.
> В Linux-папке уже лежит собранный `dist/AaronAICore` для этой системы.
>
> Если выгрузить проект на GitHub, workflow **Build standalone binaries** соберёт
> `AaronAICore.exe` (Win10/11), `AaronAICore-windows7.exe` (Python 3.8), Linux-бинарник
> и macOS `.app` и положит их в **Actions → artifacts**.

Готовый бинарник самодостаточен: Python и зависимости внутри. Модели, Vortex CLI,
настройки и 50-нейронные pack-файлы по-прежнему сохраняются в AppData пользователя.

```bash
./dist/AaronAICore --version   # версия
./dist/AaronAICore --tools     # сразу открыть Tools Center
./dist/AaronAICore             # обычный запуск
```

---

## 🧰 Tools Center

Открывается из боковой панели (`🧰 Tools`) или через `Ctrl+K` → «Tools Center».

Внутри:

1. **Система и установка VortexCode CLI**
   - автоопределение ОС/версии/ядра;
   - ручной выбор: Windows 7/8/8.1/10/11, Linux 4.x/5.x/6.x/7.x, macOS 10.13–15;
   - кнопка **«Скачать / установить Vortex CLI»** — portable ZIP с GitHub, без git;
   - если в архиве нет пакета `src/vortexcode` (например, репозиторий уже занят Aaron AI),
     установщик автоматически включает локальный **lite CLI** — бесплатный чат через пул API;
   - AI-подбор команд (можно отключить) + строгий allow-list перед выполнением;
   - запуск CLI во внешнем терминале.
2. **50 нейронов**
   - статус текущей локальной модели и активных graft-файлов;
   - кнопка активации 50 нейронов;
   - скачивание модели с прогрессом (после завершения нейроны активируются автоматически).
3. **Бесплатный пул LLM API**
   - статус узлов, обновление каталога, сброс кулдаунов;
   - стратегии `priority`, `latency_weighted`, `least_used`, `round_robin`;
   - добавление бесплатных ключей (`groq`, `gemini`, `openrouter`, `zai`, `cohere`, `nvidia`).
4. **Журнал и консоль**
   - все команды установки/скачивания и ответы бесплатного API;
   - консоль работает даже без установленного Vortex CLI (напрямую через пул).

---

## 🛰 Google Colab + uncensored Huihui-ai

Клиент уже содержит каталог моделей из [huggingface.co/huihui-ai](https://huggingface.co/huihui-ai)
и каталог Colab-сервера из `/home/ronimakaroni/Документы/гугл колаб`.

Серверная часть приложена в репозитории: **`colab/Huihui_Qwen_27B_Colab_Server.ipynb`**,
**`colab/run_huihui_qwen_colab.py`** и инструкция **`colab/README_COLAB.md`**.

Кнопка **🛰 Colab** в боковой панели (или Tools Center → «Открыть каталог Colab»):

1. Запустите `Huihui_Qwen_27B_Colab_Server.ipynb` в Google Colab с **T4 GPU**.
2. Скопируйте Cloudflare-ссылку `https://xxxx.trycloudflare.com` из ячейки 2.
3. Вставьте её в поле и нажмите **«Подключить»** → приложение переключится в режим **🛰 Colab**.
4. **«Проверить каждый»** опрашивает `/api/tags` и `/v1/models` и показывает, какие модели
   реально загружены на сервере.
5. **«Автоподбор»** выбирает модель под железо:
   - ПК: Huihui NeoHorse 4B Q4 (uncensored) при ≥ 4 ГБ свободной/общей ОЗУ;
   - Colab T4: `huihui-coder` (Qwen3.8 27B Coder390 abliterated, Q3_K_M ≈ 13.6 ГБ).

В каталоге есть и локальные abliterated-модели:

| Модель | Размер | Для чего |
| --- | --- | --- |
| Huihui NeoHorse 1 4B Q4_K | ≈ 2.6 ГБ | код/агенты, локальный ПК |
| Huihui Gemma 4 E2B Q4_K | ≈ 3.2 ГБ | чат/мультимодальность, локальный ПК |
| Huihui Qwen3.8 27B Coder390 Q3_K_M | ≈ 13.6 ГБ | Colab T4, главная uncensored-модель |
| Huihui Qwen3.8 27B Q3_K | ≈ 13.5 ГБ | Colab T4/L4/A100 |

> Для локального запуска на ПК проще всего поставить **Ollama** (ollama.com) и нажать
> **«Ollama pull»** в каталоге. Приложение также поддерживает `llama-cpp-python`, но на старых
> CPU (например, без AVX2) готовые wheel-сборки могут падать — тогда используйте Ollama или Colab.
> Если локальный движок недоступен, приложение само переключается на Colab → Free API и пишет причину.

---

## 🧠 Память (восстановление)

Старая память из `~/Desktop/modsi` (прежний Aaron) автоматически импортируется в AppData
при первом запуске: векторные записи, сессии и сообщения. Ничего не перезаписывается.

- Кнопка **🧠 Память** в боковой панели: поиск, добавление/удаление записей, повторный импорт.
- Найденные записи автоматически подмешиваются в контекст чата (RAG) — ИИ снова «помнит».
- Файл маркера: `~/.config/aaronai/.legacy_memory_migrated.json` (Linux).

---

Кнопка **«Файл»** открывает диалог сразу в папке **Рабочий стол** (а не в `dist`), запоминает
последнюю папку и поддерживает:

- **код**: `.py`, `.js`, `.ts`, `.tsx`, `.c`, `.cpp`, `.h`, `.cs`, `.java`, `.go`, `.rs`, `.rb`,
  `.php`, `.swift`, `.kt`, `.sql`, `.sh`, `.yaml`, `.toml`, `.xml`, `.json`, `.html`, `.css` и др.;
- **Word**: `.docx` (старый `.doc` сохраните как `.docx`);
- **Excel**: `.xlsx`, `.xlsm`, `.xls`, `.csv`;
- **PDF**, `.txt`, `.md` и любые другие файлы через фильтр **«Все файлы»**.

Если нужного файла не видно, переключите тип файлов на **«Все файлы»** или введите путь вручную.
Excel читается через `openpyxl`/`xlrd`, Word — через `python-docx`, PDF — через `PyMuPDF`.

---

## 🧠 Как работают «50 нейронов»

1. Вы скачиваете локальную модель (Qwen 2.5 GGUF) через настройки или Tools Center.
2. После полной загрузки создаётся файл `<model>.neurons.py` в каталоге моделей.
3. Файл содержит ровно **50 нейронов** (64-мерные веса, bias, память, счётчики активаций).
4. При локальном запросе:
   - файл импортируется и активируется;
   - нейроны оценивают запрос, добавляют выученные предпочтения в system prompt;
   - после ответа выполняется online Hebbian-обновление (graft учится).
5. Это **не перезапись весов GGUF** и не файнтюнинг — модель остаётся переносимой,
   а «мозг» адаптируется на уровне инференса.

---

## 🌐 Бесплатные LLM API

Пул работает **без ключей** через zero-auth провайдеров и поддерживает бесплатные ключи:

| Провайдер | Ключ | Тип |
| --- | --- | --- |
| Kilo Code Gateway | не нужен | zero-auth |
| OVHcloud AI Endpoints | не нужен | zero-auth |
| LLM7.io | не нужен | zero-auth |
| Pollinations AI | не нужен | zero-auth |
| Groq | `GROQ_API_KEY` | free tier |
| Google Gemini | `GEMINI_API_KEY` | free tier |
| OpenRouter | `OPENROUTER_API_KEY` | free models |
| Cerebras / Mistral / Z.AI / Cohere / NVIDIA / GitHub Models | соответствующий env | free tier |

Ключи можно добавить в Tools Center. Они хранятся локально в AppData в обфусцированном виде
(Vortex-роутер) или в зашифрованном виде (`SecretVault` для OpenAI/OpenRouter в настройках).

---

## 🖥 Поддержка систем

| Система | Статус | Примечание |
| --- | --- | --- |
| Windows 11 / 10 | ✅ | полный режим, C++ `.dll`, llama-cpp или Ollama |
| Windows 8.1 / 8 | ✅ | portable режим, Python 3.8+ |
| Windows 7 | ✅ | Python 3.8, lite-режим, Ollama для локальных моделей |
| Linux, ядро 5.x+ | ✅ | полный режим, C++ `.so` |
| Linux, ядро 4.x | ⚠️ | совместимый режим без новых syscall |
| macOS 10.13+ | ✅ | C++ `.dylib`, Apple Silicon/Intel |

---

## 🔐 Безопасность

- В репозитории **нет встроенных API-ключей, OAuth-секретов и платёжных ссылок**.
- `credentials.json`, `.env`, базы данных, модели, `.master.key` и логи исключены через `.gitignore`.
- Для Google OAuth положите свой `credentials.json` в `~/.config/aaronai/` (Linux),
  `~/Library/Application Support/AaronAI/` (macOS) или `%APPDATA%\AaronAI\` (Windows).
  В репозитории есть только безопасный шаблон `credentials.example.json`.
- AI-команды установщика никогда не выполняются слепо: проверяются allow-list и запрещённые паттерны.
- Пользовательские ключи можно не добавлять — zero-auth пула достаточно для старта.

---

## 🧪 Проверка

```bash
python -m py_compile $(find aaron_ai -name '*.py') app.py install.py
python -m pytest tests -q     # если установлен pytest
python -m aaron_ai.main       # GUI
```

---

## 📄 Лицензия и благодарности

Проект распространяется под лицензией **MIT** (см. [LICENSE](LICENSE)).

- Пул бесплатных LLM API и часть идей адаптированы из
  [VortexCode](https://github.com/otingaline71-dotcom/vortex-code) (MIT).
- Каталоги провайдеров вдохновлены `awesome-free-llm-apis`, `public-apis`, `freellmapi`,
  `OmniRoute`.
- Qwen GGUF-модели загружаются с Hugging Face.

---

## 🐙 GitHub

**https://github.com/otingaline71-dotcom/vortex-code**

Здесь же лежит VortexCode CLI, который устанавливается из Tools Center.

### Подготовка выгрузки (выполните сами)

```bash
git init
git add .
git status --ignored        # убедитесь, что .venv, credentials.json, *.gguf и *.so не попали в индекс
git commit -m "Aaron AI Core v6.1 free edition"
git branch -M main
git remote add origin https://github.com/otingaline71-dotcom/vortex-code.git
git push -u origin main
```

`credentials.json` уже вынесен в AppData и добавлен в `.gitignore`; в репозитории остаётся
только безопасный шаблон `credentials.example.json`.
