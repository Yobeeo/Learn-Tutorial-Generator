from openai import OpenAI

client = OpenAI(
  base_url = "https://integrate.api.nvidia.com/v1",
  api_key = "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"
)

try:

    completion = client.chat.completions.create(
    model="deepseek-ai/deepseek-v4-pro",
    messages=[{"role":"user","content":""}],
    temperature=1,
    top_p=0.95,
    max_tokens=16384,
    extra_body={"chat_template_kwargs":{"thinking":False}},
    stream=False
    )

    print(completion.choices[0].message.content)

except Exception as e:
    print(e)