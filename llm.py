import anthropic

client = anthropic.Anthropic()

MODEL = "claude-haiku-5-5"

# Haiku 5.5 thinks before it answers, and the thinking counts toward max_tokens.
# Without extra room the thinking can use the whole budget and the reply comes back
# empty. So max_tokens below means "room for the answer", and this is added on top.
THINKING_ROOM = 16000


def get_reply(messages, system_prompt, max_tokens = 500):
    # Streaming: a large max_tokens can take longer than a normal request allows
    with client.messages.stream(
        model = MODEL,
        max_tokens = max_tokens + THINKING_ROOM,
        system = system_prompt,
        messages = messages
    ) as stream:
        response = stream.get_final_message()

    # Skip the thinking blocks, keep only the text
    return "".join(block.text for block in response.content if block.type == "text")
