"""Worker-local audio for fixed interview lines, shared across calls using one voice configuration."""

from collections import OrderedDict
from collections.abc import AsyncIterator, Callable, Iterable

# A role's questions plus the closing line, for a few roles at once. Longer lines still stream normally.
MAX_LINES = 32
MAX_LINE_BYTES = 1024 * 1024


class ScriptAudio:
    def __init__(self):
        self._lines: OrderedDict[str, tuple[bytes, ...]] = OrderedDict()

    async def prepare(self, lines: Iterable[str], synthesize: Callable[[str], AsyncIterator[bytes]]) -> None:
        """Synthesises the lines not held yet, so a call never waits for speech it could know in advance."""
        for text in lines:
            if text not in self._lines:
                async for _ in self.stream(text, synthesize):
                    pass

    async def stream(
        self, text: str, synthesize: Callable[[str], AsyncIterator[bytes]]
    ) -> AsyncIterator[bytes]:
        if text in self._lines:
            self._lines.move_to_end(text)
            for chunk in self._lines[text]:
                yield chunk
            return

        chunks = []
        size = 0
        async for chunk in synthesize(text):
            size += len(chunk)
            if size <= MAX_LINE_BYTES:
                chunks.append(chunk)
            yield chunk

        if 0 < size <= MAX_LINE_BYTES:
            self._lines[text] = tuple(chunks)
            self._lines.move_to_end(text)
            if len(self._lines) > MAX_LINES:
                self._lines.popitem(last=False)
