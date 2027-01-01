# Privacy

[README](../README.md)

Agent Sprite Forge is a set of skills and Python tools that run on your own computer. There is no server of ours behind them, and you need no account with us. This page is about the skills; our website has a form of its own and says there what it keeps.

| Question | Answer |
|---|---|
| Which personal data do we collect? | None. The tools do not count you, follow you or report back to us. |
| What do the tools send, why, and to whom? | To paint a picture or a clip, they send the words and the reference pictures of that request to the service that paints it: through your own signed-in Codex, Antigravity or Grok CLI or, if you have set an API key, straight to that provider (OpenAI, Google, xAI, BytePlus or fal.ai). What the service keeps, and for how long, is in its own policy. |
| What does your agent see? | Claude Code, Codex, Grok or Antigravity reads the files and looks at the pictures it works on, as in any other task. Its own policy covers that. |
| What happens to API keys? | They are optional. They stay in your environment or in one file in your user folder, go only to their own provider, and are never printed or logged. |
| What stays on your computer, and for how long? | Your pictures, the finished files and a list of the calls that were made (`.forge/ledger.jsonl` in your project). They stay until you delete them. |
| Does installing tell anybody? | `npx skills` is a tool by others. It counts installs anonymously; `DISABLE_TELEMETRY=1` turns that off. The plugin and the manual way do not use it. |

Questions: [hello@suixu.ai](mailto:hello@suixu.ai)

Last changed: 2 January 2027
