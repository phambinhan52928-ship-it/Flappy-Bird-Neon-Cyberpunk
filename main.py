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
    await game.run()


if __name__ == "__main__":
    asyncio.run(main())