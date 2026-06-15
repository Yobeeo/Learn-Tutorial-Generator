"""LLM 抽象层：统一 Anthropic / OpenAI / DeepSeek / 自定义 API 的调用接口"""

import asyncio
import config


def _get_client():
    """根据配置返回对应的同步客户端和模型名"""
    provider = config.LLM_PROVIDER
    api_key = config.LLM_API_KEY

    if provider == "anthropic":
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        model = config.LLM_MODEL or "claude-sonnet-4-6"
        return client, model, "anthropic"
    else:
        from openai import OpenAI
        base_url = config.LLM_BASE_URL or "https://api.deepseek.com"
        client = OpenAI(api_key=api_key, base_url=base_url)
        model = config.LLM_MODEL or "deepseek-chat"
        return client, model, "openai_compat"


async def chat(messages: list[dict], system: str = None) -> str:
    """
    非流式对话调用。
    messages 格式: [{"role": "user/assistant", "content": "..."}]
    返回完整回复文本。
    """
    return await asyncio.to_thread(_chat_sync, messages, system)


def _chat_sync(messages: list[dict], system: str = None) -> str:
    client, model, backend = _get_client()

    if backend == "anthropic":
        kwargs = dict(model=model, max_tokens=32000, messages=messages)
        if system:
            kwargs["system"] = system
        resp = client.messages.create(**kwargs)
        texts = [b.text for b in resp.content if b.type == "text"]
        return "\n".join(texts)
    else:
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.extend(messages)
        resp = client.chat.completions.create(model=model, messages=msgs, max_tokens=32000)
        return resp.choices[0].message.content or ""


async def stream_chat(messages: list[dict], system: str = None):
    """
    流式对话调用，异步生成器，yield 文本片段。
    使用 asyncio.Queue 确保线程安全：整个同步生成器在单个线程中运行，
    通过队列将结果传回异步端。
    """
    queue = asyncio.Queue()

    def _collect():
        """在单一线程中运行整个生成器，通过队列传回结果"""
        try:
            for chunk in _stream_sync_gen(messages, system):
                queue.put_nowait(chunk)
        except Exception:
            pass
        queue.put_nowait(None)  # sentinel

    asyncio.create_task(asyncio.to_thread(_collect))

    while True:
        chunk = await queue.get()
        if chunk is None:
            break
        yield chunk


def _stream_sync_gen(messages: list[dict], system: str = None):
    """同步流式生成器"""
    client, model, backend = _get_client()

    if backend == "anthropic":
        kwargs = dict(model=model, max_tokens=32000, messages=messages)
        if system:
            kwargs["system"] = system
        with client.messages.stream(**kwargs) as stream:
            for text in stream.text_stream:
                yield text
    else:
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.extend(messages)
        stream = client.chat.completions.create(
            model=model, messages=msgs, max_tokens=32000, stream=True
        )
        for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
