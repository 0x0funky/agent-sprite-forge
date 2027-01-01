# Contributing

Thank you for wanting to help. There is little time for reviews here, so please read this before you open a pull request.

## What gets taken

- **A fault you met while you used ASF.** Show it: the command you ran and what came out, or the picture. Then the repair, as small as it can be, with a test that fails without it.
- **Something that was agreed on first.** New features, providers, models, export targets, prompts and translations start as an [issue](https://github.com/0x0funky/agent-sprite-forge/issues). Please wait for a yes before you build it, so that nobody works for nothing.

## What does not

- Faults that were only found by reading the code, and speed-ups nobody would notice. They may well be right, but each one has to be checked and kept.
- Ready-made styles, colours and prompt collections. ASF has [no look of its own](./docs/playable-games.md#your-world-not-ours), and that is on purpose.
- Listings, badges and links for other products.

## How it goes

1. One thing in one pull request, on the present `main`.
2. Say what you ran and what you did not. If a paid model or an engine is involved, say whether you really tried it there. AI help is fine; the report should be yours.
3. Run the tests: `python -m pip install -r requirements-dev.txt`, then `python -m pytest -q`. If you changed a page, also `python tools/check_links.py`.
4. Code that several skills share is edited in `shared/` and copied with `python tools/vendor_sync.py --write`.
5. No pictures for the README or the docs in this branch: everybody who installs the skills downloads it. They are on the branch [`media`](https://github.com/0x0funky/agent-sprite-forge/tree/media).

Pull requests are tested together and go in with a release, so an answer can take a while. If yours is closed and you do meet the fault in your own game, say so there, with the picture or the command, and it will be opened again.
