# Демо TeamFinder на MacBook — быстрая шпаргалка

## Развёртывание (10 минут)

```bash
# 1. Распаковать архив, зайти в папку
cd ~/Downloads/team-finder-demo/team-finder-ad

# 2. Проверить, что есть нужное (Python 3.12+, Docker Desktop)
python3 --version
docker --version        # если нет Docker: скачать https://www.docker.com/products/docker-desktop/

# 3. Виртуальное окружение + зависимости
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 4. Файл окружения
cp .env_demo .env

# 5. PostgreSQL в Docker
docker compose up -d

# 6. Миграции + суперпользователь + демо-данные
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser --email admin@teamfinder.local
# (имя/фамилию спросит — ввести любые, пароль задать admin12345)

# 7. Запуск
python manage.py runserver
```

Открыть http://localhost:8000

## Тестовые аккаунты

| Email | Пароль | Кто это |
|---|---|---|
| maria@yandex.ru | password | автор «Клона Trello», навыки Python/Django |
| petya@yandex.ru | qwerty123 | автор «Telegram-бота» |
| olga@yandex.ru | qwerty123 | дизайнер (Figma, React) |
| admin@teamfinder.local | admin12345 | суперпользователь (админка /admin) |

## Сценарий демонстрации (10–15 минут)

1. **Главная как гость** — список проектов от новых к старым, карточки,
   пагинация (16 проектов → 2 страницы).
2. **Регистрация** — новый пользователь; аватарка генерируется сама
   (первая буква имени на пастельном фоне) — требование ТЗ.
3. **Навыки (вариант 2 — главный номер)**: на своём профиле
   «+ Добавить навык» → ввод «Py» → подсказка «Python» + «Создать «Py»» →
   тег появляется/удаляется мгновенно, без перезагрузки страницы.
4. **Фильтр участников** — /users/list → «Фильтр по навыкам» → клик
   «Python» → остались только владеющие → «Сбросить».
5. **Проект**: создать свой через форму; открыть чужой проект во втором
   браузере (или инкогнито) под другим юзером → «Участвовать» → счётчик и
   список участников обновляются без перезагрузки; вернуться к своему →
   «Завершить проект» → статус «Закрыт».
6. **Валидации**: телефон «123» → ошибка; «89991234567» → сохранится как
   «+79991234567»; github_url не на github → ошибка.
7. **Админка** — http://localhost:8000/admin (права администратора из ТЗ).
8. **Тесты**: `python manage.py test` → 35 тестов, OK.

## Если что-то не так

- **«Connection refused» / ошибка БД** — Docker Desktop не запущен:
  открыть его, дождаться статуса running, затем `docker compose up -d`.
- **Порт 5432 занят** (на Mac бывает встроенный postgres):
  в docker-compose.yml заменить `"5432:5432"` на `"5433:5432"`,
  в .env поменять `POSTGRES_PORT=5433`.
- **Забыли пароль админки** — `python manage.py changepassword admin` или
  создать нового: `python manage.py createsuperuser`.
- Код репозитория: github.com/Exonyyy/team-finder-ad (приватный).
