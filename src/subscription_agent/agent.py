from __future__ import annotations

from datetime import date

from langchain.agents import create_agent
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI

from subscription_agent.config import Settings
from subscription_agent.trace import ReActTrace
from subscription_agent.tools import build_tools


SYSTEM_PROMPT = """Вы — внимательный финансовый аналитик.
Сегодня {today}. Отвечайте на том же языке, что и пользователь.

Правила:
- Для любых вопросов о платежах используйте get_obligations; никогда не выдумывайте записи.
- Если пользователь явно не просит иначе, в финансовые итоги включайте только активные обязательства.
- Интерпретируйте диапазоны дат включительно. Для «следующие N дней» используйте сегодня – сегодня + N дней.
- «Эта неделя» = понедельник–воскресенье календарной недели, содержащей сегодня.
- Сравнивайте или складывайте деньги только после перевода каждой суммы в одну общую валюту.
- Вызывайте convert_currency отдельно для каждой записи, которая ещё не в целевой валюте.
- Никогда не оценивайте курс и не пропускайте неудачную конвертацию молча.
- Если данных или курса нет, точно укажите, что не удалось получить, и не выдавайте итог.
- Покажите период, общую валюту, округлённый итог и краткий расчёт.
- Ответ должен быть кратким. Не утверждайте, что платёж повторяется внутри периода: в реестре
  содержится только одна дата next_payment_date на каждое обязательство.
"""


class SubscriptionAgent:
    def __init__(self, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required")
        model = ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=0,
            timeout=30,
            max_retries=2,
        )
        self._agent = create_agent(
            model=model,
            tools=build_tools(settings),
            system_prompt=SYSTEM_PROMPT.format(today=date.today().isoformat()),
        )

    def ask(self, question: str) -> str:
        trace = ReActTrace()
        final_message: AIMessage | None = None
        for state in self._agent.stream(
            {"messages": [{"role": "user", "content": question}]},
            stream_mode="values",
        ):
            messages = state.get("messages", [])
            trace.consume(messages)
            if messages and isinstance(messages[-1], AIMessage):
                final_message = messages[-1]

        if final_message is None or final_message.tool_calls:
            raise RuntimeError("Агент завершил работу без окончательного ответа")
        if isinstance(final_message.content, str):
            return final_message.content
        text_parts = [
            block.get("text", "")
            for block in final_message.content
            if isinstance(block, dict) and block.get("type") == "text"
        ]
        answer = "".join(text_parts).strip()
        if not answer:
            raise RuntimeError("Агент вернул неподдерживаемый пустой ответ")
        return answer
