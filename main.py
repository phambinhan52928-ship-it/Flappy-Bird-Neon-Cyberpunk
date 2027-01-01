"""Application entry point."""

import asyncio
import logging
import sys

from core.game import Game


def _web_log(message: str) -> None:
    if sys.platform == "emscripten":
        import platform as browser_platform

        browser_platform.window.console.log(message)
    else:
        print(message, flush=True)


async def main() -> None:
    _web_log("FLAPPY_MAIN_TOP")
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    _web_log("FLAPPY_MAIN_STARTED")
    game = Game()
    _web_log("FLAPPY_GAME_CONSTRUCTED")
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