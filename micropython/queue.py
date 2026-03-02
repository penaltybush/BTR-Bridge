import uasyncio

# asyncio Queue (not available in MicroPython built-in firmware)
class Queue:
    def __init__(self, maxsize=0):
        self._maxsize = maxsize
        self._items = []
        self._event = uasyncio.Event()

    def put_nowait(self, item):
        if self._maxsize > 0 and len(self._items) >= self._maxsize:
            raise IndexError("Queue full")
        self._items.append(item)
        self._event.set()

    async def get(self):
        while not self._items:
            self._event.clear()
            await self._event.wait()
        return self._items.pop(0)
