# The scores of LADDER MODE

The service behind [propovcs2.com/ladder/](https://propovcs2.com/ladder/): a Cloudflare Worker with a D1
database, at `ladder.propovcs2.com`. The page is `propovcs2site/templates/ladder.html`.

- Tests: `node --test ladder/test/*.test.js` (Node 24).
- Publish: `npx wrangler deploy`, in this folder. New tables: `npx wrangler d1 migrations apply propovcs2-ladder --remote`.
- Approve, hide or verify a row: `https://ladder.propovcs2.com/admin`, with the key (`ADMIN_KEY`, a Worker secret; it is not in the repo).
- If the map changes its rules, `RULES` in `src/code.js` changes with it and a new table starts.

The code's signature stops typing mistakes and made-up scores, no more than that: it is inside a map anyone can read.
