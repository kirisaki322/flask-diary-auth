# Дневник программиста с авторизацией

Турков В. А. · Тема 5

Продолжение [дневника из темы 4](https://github.com/kirisaki322/flask-diary-database). Авторизованные пользователи могут читать и пополнять общий дневник. Записи и аккаунты сохраняются в SQLite.

## Запуск

Выполните из корня проекта в PowerShell. Нужен Python 3.11 или новее.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m flask --app app run
```

Откройте `http://127.0.0.1:5000/home`, зарегистрируйтесь и войдите. После входа откроется главная страница с прогрессом курса. Дневник доступен по адресу `/notes`.

Пароль хранится в столбце `password` в виде хеша Werkzeug. При каждом успешном входе Flask выдаёт новый подписанный токен со сроком действия 30 минут. При истечении срока защищённые страницы перенаправляют на `/login`.

По умолчанию ключ подписи создаётся на время работы процесса. Чтобы сессии сохранялись после перезапуска, задайте постоянный случайный ключ в переменной окружения `DIARY_SECRET_KEY`. Для запуска через HTTPS установите `DIARY_HTTPS=1`, чтобы cookie передавалась только по защищённому соединению.

## База и миграции

Ревизия `0001` создаёт таблицу `notes`, ревизия `0002` добавляет столбец `subtitle`, а ревизия `0003` создаёт таблицу `users` со столбцами `id`, `username`, `email` и `password`. Для обновления базы темы 4 укажите её путь через `DIARY_DB_PATH` и выполните `python -m alembic upgrade head`. Миграция сохраняет существующие заметки.

Схема создаётся командой `alembic upgrade head`. Стандартный путь к базе — `instance/diary.sqlite3`. Для другой базы установите `DIARY_DB_PATH` перед запуском Alembic и Flask. Текущую версию схемы показывает `python -m alembic current`.

Фотография на главной странице. [NASA / JPL-Caltech / Space Science Institute](https://science.nasa.gov/svs/the-day-the-earth-smiled-101/).
