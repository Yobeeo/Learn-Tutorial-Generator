import sys
sys.path.insert(0, ".")
import pytest
import config


@pytest.mark.skipif(not config.LLM_API_KEY, reason="No API key configured")
def test_chat_simple():
    from server.llm import _chat_sync
    result = _chat_sync(
        [{"role": "user", "content": "用一句话回答：1+1等于几？只输出答案。"}]
    )
    assert "2" in result


@pytest.mark.skipif(not config.LLM_API_KEY, reason="No API key configured")
@pytest.mark.asyncio
async def test_stream_chat():
    from server.llm import stream_chat
    chunks = []
    async for chunk in stream_chat(
        [{"role": "user", "content": "用一句话回答：水的化学式是什么？"}]
    ):
        chunks.append(chunk)
    full = "".join(chunks)
    assert "H" in full and "O" in full
