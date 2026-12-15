"""Правки уроков, которые должны заменить старый текст, а не дописываться к нему."""

from __future__ import annotations

LESSON_FIXES = {
    "w2-l6": {
        "practice": (
            "Практика (письменно). 1) Откройте страницу магазина, войдите через форму "
            "student1@example.com / password123 и в Network найдите POST /ui/login: "
            "код 303, Set-Cookie stand_token. 2) Отдельно откройте /api/docs и выполните "
            "POST /api/login с теми же данными: в JSON получите token. 3) Заполните матрицу: "
            "без сессии /ui/cart возвращает 200 HTML-страницу входа, а /api/cart — 401; "
            "после POST /ui/login оба GET с cookie возвращают 200. Для отрицательной пробы "
            "очистите cookie и Authorization, а не только Bearer. Маскируйте токены в отчёте."
        )
    },
    "w2-l8": {
        "practice": (
            "Практика (письменно). 1) Откройте /api/docs и выполните GET /api/products "
            "с включённой вкладкой Network; отдельно откройте /ui/cart и найдите "
            "запросы, которые реально делает интерфейс. 2) Для /api/products и /api/cart "
            "выполните запросы через curl, сохраните код, units и время; разведите "
            "curl time_total и серверное время обработки. 3) Сравните новый и повторный "
            "connection, удалите личные заголовки из публикуемого примера."
        )
    },
    "w4-l6": {
        "practice": (
            "Практика (в Python, стенд http://localhost:8082). Проверьте response.status_code, "
            "обработайте requests.RequestException, HTTP-ошибку, невалидный JSON и пустой "
            "список. Не обращайтесь к products[0] без проверки длины; печатайте, сколько "
            "успешных измерений и сколько всего попыток. Для каждого запроса задайте timeout."
        ),
        "example": (
            "code",
            {
                "language": "python",
                "code": (
                    "import requests\n"
                    "import time\n\n"
                    "URL = 'http://localhost:8082/api/products'\n"
                    "response = None\n"
                    "try:\n"
                    "    response = requests.get(URL, timeout=5)\n"
                    "    response.raise_for_status()\n"
                    "except requests.RequestException as error:\n"
                    "    print('network/http error:', error)\n"
                    "else:\n"
                    "    try:\n"
                    "        products = response.json()\n"
                    "    except ValueError as error:\n"
                    "        print('invalid json:', error)\n"
                    "    else:\n"
                    "        first = products[0] if isinstance(products, list) and products else None\n"
                    "        if not isinstance(first, dict) or 'name' not in first:\n"
                    "            print('empty or unexpected response')\n"
                    "        else:\n"
                    "            print('товаров:', len(products), 'первый:', first['name'])\n"
                ),
            },
        ),
    },
    "w6-l3": {
        "practice": (
            "Практика на учебном магазине. Задание A: 4 VU работают 20 минут, цикл 24 с — "
            "ожидается 20*60/24*4 = 200 циклов. Задание B: 2 VU первые 300 с и 4 VU "
            "следующие 900 с — ожидается 2*300/24 + 4*900/24 ≈ 175 циклов. Разделите "
            "старты и завершения, добавьте открытую и закрытую модели и не смешивайте "
            "два расчёта в одном ответе."
        )
    },
    "w9-l2": {
        "practice": (
            "Практика. По двум срезам после GC: SessionCache 100 → 1200 объектов, 48 → 576 КБ; "
            "Buffer 300 → 310 объектов, 24 → 25 КБ. Найдите класс с наибольшим приростом, "
            "сформулируйте проверяемую гипотезу. В учебной выписке из heap dump виден путь "
            "GC root → SessionRegistry.sessions → SessionCache. Из 1200 записей 900 уже "
            "просрочены. Какой механизм проверите? Что сравните после плановой очистки?"
        ),
        "example": (
            "table",
            {
                "headers": [
                    "Класс",
                    "После GC 1: объектов",
                    "После GC 1: байт",
                    "После GC 2: объектов",
                    "После GC 2: байт",
                ],
                "rows": [
                    ["SessionCache", "100", "48 000", "1200", "576 000"],
                    ["Buffer", "300", "24 000", "310", "25 000"],
                ],
            },
        ),
    },
    "w9-l5": {
        "practice": (
            "Практика. JSR223 PostProcessor: разберите пустое и повреждённое тело, очистите "
            "прежний token, сохраняйте только новое значение. При ошибке отметьте запрос "
            "неуспешным; в Thread Group выберите Action to be taken after a Sampler error → "
            "Start Next Thread Loop либо оградите защищённую ветку условием. Проверьте три "
            "входа: успешный, неуспешный и снова успешный; после неуспешного защищённый запрос "
            "не должен выполняться, а третий вход должен использовать только новый token."
        ),
        "example": (
            "code",
            {
                "language": "groovy",
                "code": (
                    "def raw = prev.getResponseDataAsString()\n"
                    "if (!raw?.trim()) { vars.remove('token'); prev.setSuccessful(false); return }\n"
                    "try {\n"
                    "    def token = new groovy.json.JsonSlurper().parseText(raw)?.token\n"
                    "    if (token) vars.put('token', token)\n"
                    "    else { vars.remove('token'); prev.setSuccessful(false) }\n"
                    "} catch (Exception error) {\n"
                    "    vars.remove('token')\n"
                    "    prev.setSuccessful(false)\n"
                    "}\n"
                ),
            },
        ),
    },
    "w9-l11": {
        "practice": (
            "Практика. Решите четыре задачи. Для каждой запишите вывод и способ его проверить.\n"
            "1. PostgreSQL. Поиск по email вернул одну строку за 480 мс. В плане Seq Scan on users, "
            "Rows Removed by Filter = 999999. Какой индекс проверите? Какие два замера нужны, "
            "если в таблицу также часто добавляют строки?\n"
            "2. Kubernetes. У контейнера limit 256 MiB, lastState.terminated.reason = OOMKilled, "
            "restartCount вырос с 2 до 3, restartPolicy = Always. Что установлено? "
            "Какие метрики нужны, чтобы проверить гипотезу об утечке?\n"
            "3. JMeter. Цель — в среднем 10 завершённых транзакций/с, каждая содержит "
            "три HTTP-пробы без повторов. Рассчитайте общую цель Constant Throughput Timer "
            "в пробах за минуту. Как проверите число успешных транзакций?\n"
            "4. Kafka. Пять партиций и два потребителя одной обычной группы. Предложите "
            "равномерное назначение. Что изменится при семи потребителях? Как дать двум "
            "приложениям независимое чтение одного потока событий?"
        )
    },
}
