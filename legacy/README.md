# legacy/ — старый полный интерфейс Aaron AI

Этот каталог хранит прежний моно-файл `aaron_ai_core.py` и старые Windows-артефакты
(C# launcher, PyInstaller spec, EXE-заготовки). Современное приложение находится в
`aaron_ai/` и запускается через `app.py` / `START_AARON_AI.sh` / `START_AARON_AI.cmd`.

В legacy-версии уже:

- отключены все подписки, тарифы и лицензионные ключи;
- удалён тройной консилиум (Shadow Council);
- облачные запросы идут через бесплатный пул VortexCode;
- при скачивании локальной модели активируется 50-нейронный `NeuralGraft`;
- добавлены Tools Center, установщик VortexCode CLI и GitHub-ссылка.

Запуск legacy-версии из корня проекта:

```bash
python aaron_ai_core.py
```

или из этого каталога:

```bash
python legacy/aaron_ai_core.py
```

Старые `.exe`/`.bin`/`.dll` из этого каталога не предназначены для Linux/macOS и
исключены из git через `.gitignore`.
