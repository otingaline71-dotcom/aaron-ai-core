# 🛰 Google Colab GPU — Huihui-ai uncensored models

Эта папка содержит **серверную часть** для Google Colab и инструкцию по запуску.
Клиент Aaron AI подключается к Colab через Cloudflare-туннель и использует
модели Huihui-ai с открытыми ограничениями (abliterated/uncensored).

## Файлы

- `Huihui_Qwen_27B_Colab_Server.ipynb` — готовый ноутбук для Colab (T4 GPU).
- `run_huihui_qwen_colab.py` — тот же сервер скриптом (если запускаете вручную).
- `colab_worker_server.py` — вспомогательный Colab-воркер (Ollama + proxy).

## Модели

| Модель | Размер | Где запускать |
| --- | --- | --- |
| `huihui-coder` — Huihui Qwen3.8 27B Coder390 abliterated (Q3_K_M) | ≈ 13.6 ГБ | Colab T4 |
| `huihui-27b` — Huihui Qwen3.8 27B abliterated (Q3_K) | ≈ 13.5 ГБ | Colab T4/L4/A100 |
| Huihui NeoHorse 1 4B abliterated (Q4_K) | ≈ 2.6 ГБ | локальный ПК |
| Huihui Gemma 4 E2B abliterated (Q4_K) | ≈ 3.2 ГБ | локальный ПК |

Репозитории: [huggingface.co/huihui-ai](https://huggingface.co/huihui-ai).

## Запуск в Google Colab

1. Откройте [Google Colab](https://colab.research.google.com/).
2. `Среда выполнения → Сменить среду → T4 GPU`.
3. Загрузите `Huihui_Qwen_27B_Colab_Server.ipynb` (`Файл → Загрузить блокнот`).
4. Запустите **ячейку 1**: установятся Ollama, Cloudflared, скачается модель
   `huihui-coder` (Q3_K_M, алиасы `huihui-coder` и `huihui-qwen`).
5. Запустите **ячейку 2**: появится ссылка вида
   `https://xxxx.trycloudflare.com` и скопируется в буфер обмена.
6. В Aaron AI нажмите **🛰 Colab** → вставьте ссылку → **Подключить**.
7. Нажмите **«Проверить каждый»** — клиент опросит `/api/tags` и `/v1/models`
   и покажет, какие модели реально загружены.
8. Выберите `huihui-coder` (или нажмите **⬇ Pull на Colab**, чтобы докачать другую
   модель) — режим переключится на **🛰 Colab**.

## Автоподбор

- **Colab**: по умолчанию T4/15 ГБ → `huihui-coder` (27B Q3_K_M).
- **ПК**: клиент смотрит ОЗУ/GPU и выбирает Huihui NeoHorse 4B (≥ 4 ГБ бюджета)
  или более лёгкую модель.

## Локальный ПК (без Colab)

Поставьте [Ollama](https://ollama.com/download) и в Aaron AI откройте
🛰 Colab → локальная модель → **Ollama pull**. Либо используйте `llama-cpp-python`.

> На старых CPU (без AVX2) готовые wheel-сборки llama-cpp могут падать;
> Ollama или Colab — надёжный путь.
