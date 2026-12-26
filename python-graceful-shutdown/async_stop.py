import asyncio
import signal


async def main():
    loop = asyncio.get_running_loop()
    loop.add_signal_handler(signal.SIGTERM, asyncio.current_task().cancel)
    try:
        await asyncio.sleep(3600)  # your real work
    finally:
        print("cleanup ran", flush=True)

asyncio.run(main())
