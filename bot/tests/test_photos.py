import asyncio

from app.photos import PhotoBuffer


def test_buffer_limit_and_dedupe():
    b = PhotoBuffer(3)
    for f in ["a", "a", "b", "c", "d"]:
        b.add(1, f)
    assert b.get(1) == ["a", "b", "c"] and b.full(1)
    assert b.clear(1) == ["a", "b", "c"] and b.get(1) == []


def test_debounce_fires_once():
    calls = []

    async def main():
        b = PhotoBuffer(3)

        async def fn():
            calls.append(len(b.get(1)))

        for f in ["a", "b", "c"]:          # альбом: три апдейта подряд
            b.add(1, f)
            b.debounce(1, 0.05, fn)
        await asyncio.sleep(0.15)

    asyncio.run(main())
    assert calls == [3]
