from __future__ import annotations

import logging
from functools import lru_cache

from fastapi import FastAPI, HTTPException

from subscription_agent.agent import SubscriptionAgent
from subscription_agent.config import Settings
from subscription_agent.models import AskRequest, AskResponse


logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
app = FastAPI(title="Smart Subscriptions Agent", version="0.1.0")


@lru_cache(maxsize=1)
def get_agent() -> SubscriptionAgent:
    return SubscriptionAgent(Settings.from_env())


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest) -> AskResponse:
    try:
        return AskResponse(answer=get_agent().ask(payload.question))
    except Exception as exc:
        logging.getLogger(__name__).exception("Ошибка запроса агента")
        raise HTTPException(status_code=503, detail=str(exc)) from exc

