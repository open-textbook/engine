# AGENTS.md — the tools

One TypeScript package, one entry point, for every non-Python check and measurement.

```
node tools/build.mjs tools                # build first: tools/dist/ is not committed (or npm run build)
node tools/dist/cli.js help [<command>]   # the command list and every flag, generated from SURFACE
node tools/dist/cli.js help --check       # prove each usage line against its parser
node tools/dist/cli.js types --list       # the type work list
```

**The kit's contract is one table, run twice.** `lib/kit-contract.ts` holds each assertion as
a row (name = failure message, `tier` `pure`/`dom`/`both`, export covered). `kit-pure` runs
`pure`+`both` under `node`; `kit` serves the compiled module to a page
(`/__kit-contract.js`) and runs `dom`+`both`. An export with no row, or a `tier` no runner
reads, fails; `--list` prints one tier's rows.

## Layout

`build.mjs` bootstraps (plain JS); `src/cli.ts` is the command table; `src/lib/` holds
`browser.ts` (Playwright and the servers), `flags.ts`, `layouts.ts`, `routes.ts`,
`report.ts`; `src/commands/` one file per command, each exporting `SURFACE`; `dist/` is
compiled and git-ignored: `scripts/check.sh`, `scripts/preview-themes.sh`, the test suite
(`tests/conftest.py`) and the CI setup action build it before use.

## Rules

- **`run(argv): Promise<number>` returns the exit code**, never `process.exit`.
- **One argument table per command.** Export `SURFACE` (`{ positional, flags }`) to
  `parseArgs`; no second place for a flag, no prose usage string. A flag valid only with
  another is not expressible: say so, do not special-case it.
- **A check that examines nothing fails**; `Report.print` always states the count.
- **A warning is not an error unless the caller says so**; the exit code carries it.
- **Nothing is bundled or minified**: `tsc`, one file per source, comments kept, `prettier`.
  `tsconfig.kit.json` and `tsconfig.tools.json` emit with `noCheck`; `tsconfig.json` checks
  and `tools types` ratchets.
- **Playwright resolves at runtime** (`PLAYWRIGHT_PATH`, the bare specifier, then a mise
  install), only in `lib/browser.ts`; it is not a dependency.
- **A measured page is the build's answer**: `lib/routes.ts` reads the directory passed; a
  missing route is an error, never a constant or a fallback.
- **Two servers**: `serveStatic` intercepts requests (a directory route without
  its trailing slash 404s); only `budget` binds a port, because `transferSize` exists only
  across the network stack.
