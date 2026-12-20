# Как запустить проект

## Что нужно
- Python **3.12 или новее** (проект сделан на 3.14). Скачать: python.org. При установке на Windows
  отметьте **«Add python.exe to PATH»**.
- Интернет — только если в папке нет `data/raw` (тогда ноутбук скачает данные заново, примерно 1 час).
- Около 3 ГБ свободного места (сырые данные 2,2 ГБ).

## 1. Окружение (один раз)

Откройте терминал (PowerShell) **в папке проекта**:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

На macOS / Linux вместо второй строки: `source .venv/bin/activate`.

Проверка: `python -c "import sklearn; print(sklearn.__version__)"` должно вывести `1.10.0`.

> Если PowerShell пишет «running scripts is disabled», выполните один раз:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, или не активируйте окружение,
> а вызывайте программы напрямую: `.\.venv\Scripts\python.exe`, `.\.venv\Scripts\streamlit.exe`.

## 2. Ноутбук `rating_ladder.ipynb`

**Ноутбук уже выполнен**: все графики, таблицы и цифры сохранены внутри файла.
Чтобы просто посмотреть результаты, его **не нужно запускать**. Достаточно открыть.

Как открыть:
- **VS Code:** открыть файл → справа вверху «Select Kernel» → выбрать `.venv`.
- **Jupyter в браузере:** `jupyter notebook` (или `jupyter lab`) → открыть `rating_ladder.ipynb`.

Как перезапустить полностью:
- в VS Code / Jupyter: **Run All** (Выполнить все);
- или из терминала:
  ```powershell
  jupyter nbconvert --to notebook --execute --inplace rating_ladder.ipynb --ExecutePreprocessor.timeout=-1
  ```

| Ситуация | Сколько идёт |
|---|---|
| `data/raw/` на месте (обычный случай) | около 10 минут; к интернету не обращается |
| `data/raw/` нет | около 1 часа: скачивает ~1 800 файлов с chess.com по одному запросу в секунду |

Что создаёт ноутбук:
- `data/chess.db` — база SQLite (пересоздаётся с нуля при каждом запуске);
- `models/outcome_model.joblib` — модели для дашборда;
- `reports/figures/*.png` — 14 графиков.

**Важно:** файл `data/raw/selected_players.csv` — это наша выборка из 600 игроков. Если его удалить,
поиск игроков запустится заново, и выборка будет **другой** (данные chess.com меняются каждый день).
Не удаляйте `data/raw/`.

## 3. Дашборд

```powershell
streamlit run app.py
```

Откроется браузер на `http://localhost:8501`. Остановить: `Ctrl + C` в терминале.

Дашборд ничего не обучает. Он читает `data/chess.db` и `models/outcome_model.joblib`.
Если их нет, на странице будет сообщение «Run the notebook first». Тогда сначала запустите ноутбук.

## 4. Картинка схемы БД (если меняли схему)

```powershell
python reports/draw_schema.py
```

## Частые проблемы

| Проблема | Решение |
|---|---|
| `ModuleNotFoundError` | окружение не активировано, или в VS Code выбран не тот kernel |
| Предупреждение `InconsistentVersionWarning` при загрузке модели | другая версия scikit-learn. Поставьте 1.10.0 или перезапустите ноутбук, чтобы модели сохранились заново |
| `pip install` не может найти версию пакета | Python слишком старый. Установите 3.12+ |
| Команда в `cmd` ломается на пути с `&` (папка `DM&S`) | используйте PowerShell или берите путь в кавычки |
| Дашборд показывает старые данные | `Ctrl + C`, затем снова `streamlit run app.py` (сбрасывает кэш) |
