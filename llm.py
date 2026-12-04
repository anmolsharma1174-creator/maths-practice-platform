import anthropic

client = anthropic.Anthropic()


def get_reply(messages, system_prompt, max_tokens = 500):
    response = client.messages.create(
        model = "claude-haiku-5-5",
        max_tokens = max_tokens,
        system = system_prompt,
        messages = messages
    )
    
    for resp in response.content:
        if resp.type == "text":
            return resp.text
    return ""