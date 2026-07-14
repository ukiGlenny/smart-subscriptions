from __future__ import annotations

import argparse
import logging

from subscription_agent.agent import SubscriptionAgent
from subscription_agent.config import Settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Спросить у агента по умным подпискам")
    parser.add_argument("question", nargs="+", help="вопрос на естественном языке")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    answer = SubscriptionAgent(Settings.from_env()).ask(" ".join(args.question))
    print(f"Финальный ответ: {answer}")


if __name__ == "__main__":
    main()

