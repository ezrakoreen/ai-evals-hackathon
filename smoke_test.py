"""One cheap call to confirm the Claude API works with the eval's model settings.

Run: uv run smoke_test.py
Credentials come from `ant auth login` or ANTHROPIC_API_KEY; nothing is read from this repo.
"""

import sys

import anthropic

MODEL = "claude-fable-5-2"
EFFORT = "medium"

client = anthropic.Anthropic()

try:
    # No refusal fallback on purpose: the eval measures this model, so a reply
    # served by a different one must show up as a refusal, not as an answer.
    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        output_config={"effort": EFFORT},
        messages=[{"role": "user", "content": "Reply with the single word: ready"}],
    )
except TypeError as e:
    # The SDK raises this before sending anything when it finds no credential.
    if "authentication method" not in str(e):
        raise
    sys.exit("No credentials found. Run `ant auth login`, or set ANTHROPIC_API_KEY.")
except anthropic.AuthenticationError as e:
    sys.exit(f"Not signed in or key rejected: {e.message}")
except anthropic.PermissionDeniedError as e:
    sys.exit(f"Signed in, but this org cannot use {MODEL}: {e.message}")
except anthropic.RateLimitError as e:
    sys.exit(f"Rate limited: {e.message}")
except anthropic.APIStatusError as e:
    sys.exit(f"API error {e.status_code}: {e.message}")
except anthropic.APIConnectionError as e:
    sys.exit(f"Could not reach the API: {e}")

if response.stop_reason == "refusal":
    sys.exit(f"Refused: {response.stop_details}")

text = "".join(block.text for block in response.content if block.type == "text")
print(f"model:  {response.model}")
print(f"reply:  {text.strip()}")
print(f"tokens: {response.usage.input_tokens} in / {response.usage.output_tokens} out")

if response.model != MODEL:
    sys.exit(f"Served by {response.model}, expected {MODEL}")
