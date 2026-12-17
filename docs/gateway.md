# Through a gateway

A **gateway** routes requests to different model services through one address. For example,
[LiteLLM](https://docs.litellm.ai/) can offer GPT and Claude with one key. Configure it once in
[`~/.otto/config.json`](config.md). Use your gateway's address and model name in place of the examples.

```json
{"gateway": {"api_base": "http://127.0.0.1:4000/v1", "api_key_env": "GATEWAY_API_KEY"},
 "model": "gw-gpt-6-astra", "reasoning_effort": "high"}
```

`/model` shows a saved list first if you've set one. Otherwise Otto asks the gateway which models it serves.
The model's name picks the [API](glossary.md#conversations-and-models): a name containing `claude-`
goes to the Messages API at the base without `/v1` (or `gateway.anthropic_api_base`), a name containing `gemini-` to
Chat Completions at the base (some gateways serve Gemini only there), anything else to Responses.

Switching between APIs in a running session converts `transcript.json` to the new format and tells the model.
Earlier reasoning is left out, because it only verifies for the model that wrote it.

A gateway prefix such as `gw-` is ignored when looking up built-in prices and context windows.

## Pinning an account

`"accounts": {"gw-": "team-a"}` in `gateway` sends every `gw-` model to that one account behind the gateway, using
LiteLLM's deployment names: `gw-gpt-6-astra` goes out as `gw/gpt-6-astra@team-a`. This keeps the prompt cache on one
account instead of a random one per request. The session still shows and prices the model under its own name; other
models are not affected.
