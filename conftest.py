import os

# llm.py builds an Anthropic client on import, which needs a key to exist.
# Tests never call the API, so a dummy key is enough when no real one is set.
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key-not-used")
