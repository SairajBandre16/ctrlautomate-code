from ollama import chat

stream = chat(
    model="qwen3:1.7b",
    messages=[{"role": "user", "content": "Give three tips for naming log files."}],
    think=False,
    stream=True,
)
for chunk in stream:
    print(chunk.message.content, end="", flush=True)
print()
