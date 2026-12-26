import shutil

from ollama import chat


def disk_free_gb(path: str) -> float:
    """Return the free disk space in GB for a folder.

    Args:
        path: The folder to check, for example /home
    """
    return round(shutil.disk_usage(path).free / 1e9, 1)


TOOLS = {"disk_free_gb": disk_free_gb}
messages = [
    {"role": "system", "content": "Never guess a value a tool can return: call the tool."},
    {"role": "user", "content": "How much free space is left on / ? Answer in one sentence."},
]
for _ in range(5):  # a hard limit, so a confused model can't loop forever
    response = chat(model="qwen3:1.7b", messages=messages, tools=list(TOOLS.values()), think=False)
    messages.append(response.message)
    if not response.message.tool_calls:
        print(response.message.content)
        break
    for call in response.message.tool_calls:
        print("tool call:", call.function.name, call.function.arguments)
        result = TOOLS[call.function.name](**call.function.arguments)
        messages.append({"role": "tool", "tool_name": call.function.name, "content": str(result)})
