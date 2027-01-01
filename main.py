"""Application entry point."""

import asyncio
import logging

from core.game import Game


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    game = Game()
    while game.running:
        game.step()
        await asyncio.sleep(0)
    game.shutdown()


def start() -> None:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        asyncio.run(main())
    else:
        asyncio.create_task(main())


start()