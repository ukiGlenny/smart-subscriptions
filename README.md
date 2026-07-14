# Умный реестр подписок

Backend-ядро и AI-интеграция для вопросов о подписках и регулярных платежах. Агент на
LangChain сам выбирает инструменты, получает локальные обязательства, запрашивает валютные
курсы и формирует ответ без выдуманных данных.

## Что реализовано

- `get_obligations(status=None, category=None)` читает и валидирует JSON-реестр из 12 записей;
- `convert_currency(amount, from_currency, to_currency)` получает последний доступный курс
  Frankfurter и явно сообщает об ошибках;
- LangChain `create_agent` выполняет готовый tool-calling/ReAct-цикл;
- каждый вызов инструмента логируется как `Thought / Action / Action Input / Observation`;
- HTTP API на FastAPI: `POST /ask` и `GET /health`;
- Dockerfile, Docker Compose и unit-тесты с изолированным mock HTTP transport.

## Архитектура

```mermaid
flowchart TD
    U[Пользователь] --> API[FastAPI /ask]
    API --> A[LangChain agent]
    A --> O[get_obligations]
    O --> J[(JSON fixture)]
    A --> C[convert_currency]
    C --> F[Frankfurter API]
    O --> A
    C --> A
    A --> API
```

Бизнес-функции отделены от LangChain-обёрток. Поэтому чтение данных и конвертация тестируются
без LLM, а HTTP-клиент подменяется без обращения к сети.

## Выбор LLM

По умолчанию используется `gpt-4.1-mini`: модель поддерживает structured tool calling, достаточно
надёжна для выбора инструментов и арифметики и заметно дешевле большой модели. Имя модели задаётся
через `OPENAI_MODEL`, поэтому смена совместимой OpenAI-модели не требует изменения кода.

## Запуск через Docker Compose

Требования: Docker с Compose и ключ OpenAI API.

```bash
cp .env.example .env
# вставить OPENAI_API_KEY в .env
docker compose up --build
```

После запуска:

```bash
curl -s http://localhost:8000/health

curl -s http://localhost:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Есть ли у меня платежи на этой неделе?"}'
```

Swagger UI доступен по адресу `http://localhost:8000/docs`. ReAct-трейс выводится в консоль
контейнера (`docker compose logs -f agent`).

Одноразовый CLI-запрос в контейнере:

```bash
docker compose run --rm agent \
  subscriptions-agent "Какая категория обходится мне дороже всего?"
```

## Локальный запуск и тесты

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp .env.example .env
export OPENAI_API_KEY='sk-...'

uvicorn subscription_agent.api:app --reload
pytest
ruff check .
```

Тесты не требуют API-ключа или интернета.

## Пример полного ReAct-трейса

Границы недели вычисляются от даты, переданной агенту в системном prompt. Для даты `2026-07-10`
текущая неделя — 6–12 июля. Полный пример, включая все записи в `Observation`, сохранён в
[`docs/react_trace_example.txt`](docs/react_trace_example.txt). Ниже его компактное представление:

```text
User: Есть ли у меня платежи на этой неделе?
Thought: I need verified external data before answering.
Action: get_obligations
Action Input: {"status":"active"}
Observation: [{"title":"Netflix","next_payment_date":"2026-07-12",...},
              {"title":"Mobile plan","next_payment_date":"2026-07-11",...}, ...]
Final Answer: Да. До конца текущей недели есть 2 активных платежа:
- Mobile plan — 750 RUB, 11 июля;
- Netflix — 9,99 USD, 12 июля.
```

`Thought` здесь — краткое проверяемое обоснование следующего действия, а не скрытая внутренняя
цепочка рассуждений модели. Аргументы и результаты каждого инструмента логируются полностью.

## Обработка ошибок и защита от галлюцинаций

- JSON проходит Pydantic-валидацию до передачи модели.
- Денежные значения разных валют нельзя складывать до конвертации.
- При HTTP-ошибке, неожиданном JSON или отсутствии нужного курса инструмент возвращает агенту
  структурированную ошибку вместо аварийного завершения цикла.
- Prompt запрещает оценивать курс, пропускать неудачную конвертацию или выдавать частичную сумму за
  полный результат.
- Одинаковые валюты не вызывают внешний API.

## Ограничения

- Реестр — локальная фикстура одного пользователя; нет БД, авторизации и CRUD.
- Запись содержит только ближайшую дату платежа. Агент не экстраполирует ежемесячные повторы.
- Используется последний доступный курс, без исторических курсов и комиссии банка.
- Frankfurter основан на публичных источниках и сейчас не публикует RUB. Поэтому сценарий перевода
  в рубли честно завершится сообщением о недоступном курсе, пока RUB отсутствует у провайдера. В
  production нужен согласованный резервный источник курса; скрытый fallback намеренно не добавлен.
- Корректность оркестрации зависит от LLM. Для финансового списания результат потребовал бы
  дополнительной детерминированной проверки, но этот сервис выполняет только аналитику.
- Трейс может содержать финансовые данные, поэтому в production его нужно редактировать и хранить с
  ограниченным доступом.


## Структура проекта

```text
data/                         JSON-фикстура
src/subscription_agent/
  agent.py                    prompt и агентный цикл
  api.py                      FastAPI
  currency.py                 Frankfurter client
  repository.py               чтение и фильтрация реестра
  tools.py                    LangChain tools
  trace.py                    консольный ReAct-трейс
tests/                        unit-тесты
Dockerfile
docker-compose.yml
```

