from __future__ import annotations

import json
import logging
from collections.abc import Iterable

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage


logger = logging.getLogger("subscription_agent.react")


class ReActTrace:
    """Выводит инспектируемый трек действий без раскрытия скрытой цепочки рассуждений."""

    def __init__(self) -> None:
        self._seen: set[str] = set()

    def consume(self, messages: Iterable[BaseMessage]) -> None:
        for message in messages:
            identity = str(getattr(message, "id", None) or id(message))
            if identity in self._seen:
                continue
            self._seen.add(identity)
            if isinstance(message, AIMessage) and message.tool_calls:
                logger.info("Thought: I need verified external data before answering.")
                for call in message.tool_calls:
                    logger.info("Action: %s", call["name"])
                    logger.info(
                        "Action Input: %s",
                        json.dumps(call["args"], ensure_ascii=False, default=str),
                    )
            elif isinstance(message, ToolMessage):
                logger.info("Observation: %s", message.content)
