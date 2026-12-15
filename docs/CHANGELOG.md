# Change Log

## 15.12.2026

- Исправлены Ruff-ошибки в миграции `interview_review` и модели `interview`.
- `/exams` фильтрует неопубликованные курсы, уроки и квизы; `/submit` требует вход и сохраняет попытку в `exam_attempts`; добавлен `/exams/history`.
- Поиск получил `offset/limit`, точный `total`, экранирование `%`/`_` и фильтр публикации курса.
- `/admin/answers` получил серверную пагинацию.
- `token_only` отключён в production; frontend входит через HttpOnly-cookie без raw-токена в JSON.
- Header снова показывает навигацию на 1440px; добавлены busy-состояния сохранений.
- Добавлены API-тесты экзаменов, поиска и очереди вычитки; README/ROADMAP/IMPLEMENTATION_STATUS синхронизированы.
- Подготовлен пакет для независимого ревью: `docs/REVIEW_BRIEF_CURRENT.md`.

## 26–27.11.2026

- Добавлены `/exams`: модульные контрольные (10 вопросов) и итоговый экзамен (20 вопросов).
- Добавлен `/glossary` — словарь терминов с поиском.
- Добавлен `/final-project` — чек-лист артефактов с прогрессом в браузере.
- Добавлен `/jmeter-simulator` — проверка конфигурации Thread Group.
- Перемешивание вариантов квизов во всех 9 неделях; исправлено «верный ответ всегда первый».
- Добавлен разбор закона Литтла в урок 6.3.
- Созданы документы аудита: COURSE_AUDIT, INTERVIEW_ANALYSIS, COURSE_GAPS, COURSE_CURRICULUM, PRACTICE_CATALOG, FINAL_PROJECT, IMPLEMENTATION_STATUS.
- API `/interviews` отдаёт русские уровни.
- DOCX-таблицы сохраняют место; тесты DOCX/cleanup.
- Серверная пагинация `/admin/interview`, janitor preview, TTL/lock.
- Удалены дубли вопросов квизов, 586 approved без proposed.

## Ранее

- 71 урок, 714 вопросов, 586 ответов собеседований.
- Импорт курса, `/interviews`, AI-тренажёр, mock-interview, финальный проект.
