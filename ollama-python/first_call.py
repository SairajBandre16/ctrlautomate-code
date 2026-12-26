from ollama import chat

response = chat(
    model="qwen3:1.7b",
    messages=[{"role": "user", "content": "In one sentence: what does a cron job do?"}],
    think=False,
)
print(response.message.content)
print(f"{response.eval_count} tokens in {response.eval_duration / 1e9:.1f} s, "
      f"model load {response.load_duration / 1e9:.1f} s")
