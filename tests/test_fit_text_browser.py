"""The loader's `fitText`, run on a drawn figure in a real browser.

Text whose ink leaves the top of the frame moves down, text past the bottom moves up,
text wider than the frame is narrowed, and a rotated axis title, whose `getBBox` is in
its own rotated space, is left as drawn.

    uv run python -m pytest tests/test_fit_text_browser.py -m browser -q
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from textbook.book import repo_root

LOADER = repo_root() / "assets" / "figures" / "figures.js"
PLAYWRIGHT_CANDIDATES = (
    "playwright",
    "/home/leon/.local/share/mise/installs/npm-playwright/latest/node_modules/playwright",
)

FIGURE = """
export function mount(host) {
  host.innerHTML = `<svg viewBox="0 0 200 100" width="400" height="200">
    <text id="top" x="100" y="2" text-anchor="middle" font-size="12">Top label</text>
    <text id="bottom" x="100" y="104" text-anchor="middle" font-size="12">Bottom gq</text>
    <text id="inside" x="150" y="75" text-anchor="middle" font-size="12">Inside</text>
    <text id="wide" x="0" y="50" font-size="12">A label far too long to fit inside this frame</text>
    <text id="title" x="14" y="50" text-anchor="middle" font-size="10"
          transform="rotate(-90 14 50)">Vertical axis</text>
  </svg>`;
}
"""

PROBE = r"""
import fs from "node:fs";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PATH || "playwright");
const [loader, figure] = process.argv.slice(2);

const browser = await (async () => {
  try { return await chromium.launch({ headless: true, channel: "chrome" }); }
  catch { return await chromium.launch({ headless: true }); }
})();
const page = await browser.newPage();
const files = {
  "/": ["text/html", '<!doctype html><maths-figure data-figure="probe"></maths-figure>' +
        '<script type="module" src="/figures.js"></script>'],
  "/figures.js": ["text/javascript", fs.readFileSync(loader, "utf-8")],
  "/probe.js": ["text/javascript", fs.readFileSync(figure, "utf-8")],
};
await page.route("http://fit.test/**", (r) => {
  const hit = files[new URL(r.request().url()).pathname];
  return hit
    ? r.fulfill({ status: 200, contentType: hit[0], body: hit[1] })
    : r.fulfill({ status: 404, body: "" });
});
await page.goto("http://fit.test/");
await page.waitForSelector("maths-figure svg");
await page.waitForTimeout(100);
const out = await page.evaluate(() => {
  const svg = document.querySelector("maths-figure svg");
  const frame = svg.getBoundingClientRect();
  const k = frame.width / 200;
  const result = {};
  for (const text of svg.querySelectorAll("text")) {
    const ink = text.getBoundingClientRect();
    result[text.id] = {
      y: Number(text.getAttribute("y")),
      textLength: text.getAttribute("textLength"),
      top: (ink.top - frame.top) / k,
      bottom: (ink.bottom - frame.top) / k,
      left: (ink.left - frame.left) / k,
      right: (ink.right - frame.left) / k,
    };
  }
  return result;
});
await browser.close();
console.log(JSON.stringify(out));
"""


def _playwright_path() -> str | None:
    for candidate in (os.environ.get("PLAYWRIGHT_PATH"), *PLAYWRIGHT_CANDIDATES):
        if not candidate:
            continue
        result = subprocess.run(
            ["node", "-e", f"console.log(require.resolve({json.dumps(candidate)}))"],
            capture_output=True,
            text=True,
            check=False,
            cwd=str(repo_root()),
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    return None


@pytest.fixture(scope="module")
def fitted(tmp_path_factory) -> dict:
    if shutil.which("node") is None:
        pytest.skip("node is not on PATH")
    module = _playwright_path()
    if module is None:
        pytest.skip("playwright is not installed; set PLAYWRIGHT_PATH")
    work: Path = tmp_path_factory.mktemp("fit-text")
    (work / "probe.mjs").write_text(PROBE, encoding="utf-8")
    (work / "probe.js").write_text(FIGURE, encoding="utf-8")
    result = subprocess.run(
        ["node", str(work / "probe.mjs"), str(LOADER), str(work / "probe.js")],
        capture_output=True,
        text=True,
        check=False,
        cwd=str(repo_root()),
        env={**os.environ, "PLAYWRIGHT_PATH": module},
    )
    assert result.returncode == 0, f"fit probe failed:\n{result.stdout}\n{result.stderr}"
    return json.loads(result.stdout)


@pytest.mark.browser
def test_text_past_the_top_moves_down_into_the_frame(fitted):
    top = fitted["top"]
    assert top["y"] > 2, f"the label moved up, away from the frame: {top}"
    assert top["top"] >= -0.5, f"the label still leaves the top: {top}"


@pytest.mark.browser
def test_text_past_the_bottom_moves_up_into_the_frame(fitted):
    bottom = fitted["bottom"]
    assert bottom["y"] < 104, bottom
    assert 95 <= bottom["bottom"] <= 100.5, f"the label was not placed at the bottom edge: {bottom}"


@pytest.mark.browser
def test_in_bounds_text_in_a_scaled_svg_is_left_alone(fitted):
    inside = fitted["inside"]
    assert inside["y"] == 75, f"the in-bounds label moved: {inside}"
    assert inside["textLength"] is None, f"the in-bounds label was squeezed: {inside}"


@pytest.mark.browser
def test_text_wider_than_the_frame_is_narrowed_to_it(fitted):
    wide = fitted["wide"]
    assert wide["textLength"], "the overflowing label was not narrowed"
    assert wide["right"] <= 201, wide


@pytest.mark.browser
def test_a_rotated_axis_title_inside_the_frame_is_not_squeezed(fitted):
    title = fitted["title"]
    assert title["textLength"] is None, f"the rotated title was squeezed: {title}"
    assert title["left"] >= -0.5 and title["top"] >= 0, title
