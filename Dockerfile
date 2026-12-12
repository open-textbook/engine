FROM node:22-bookworm-slim AS node

FROM python:3.12-slim

COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -sf ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -sf ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

WORKDIR /app
COPY . /app

# The wheel carries the Python package, the core assets, themes and tools
# (see pyproject.toml). KaTeX is resolved by the booklet renderer from beside
# that module, and the pinned Mermaid build by `textbook.vendor` from the same
# place; Pagefind is on PATH for `textbook.search`.
RUN pip install --no-cache-dir /app \
    && npm install --prefix "$(python -c 'import os, textbook; print(os.path.dirname(textbook.__file__))')/js" \
        --omit=dev katex@0.19.1 @mermaid-js/tiny@12.4.1 \
    && npm install -g pagefind@1.6.0 \
    && npm cache clean --force

COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
