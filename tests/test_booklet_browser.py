"""The formulae booklet's panel in a real browser: the pop-out carries the palette, and a
cancelled drag lets go of the panel.

Browser tests over a built `site/`, skipped where the site or Playwright is absent.
Document Picture-in-Picture is stubbed with a same-origin iframe, which is a real
`Window` with a real document, so the copy of the scheme attributes is measured.
"""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from textbook.book import repo_root

ROOT = repo_root()
SITE = ROOT / "site"
BROWSER_LIB = ROOT / "tools" / "dist" / "lib" / "browser.js"
ROUTE = "/gcse-maths/higher/chapter-1/section-1.1/learn/"

pytestmark = pytest.mark.browser

SCRIPT = r"""
import { pathToFileURL } from "node:url";
const [lib, site, route] = process.argv.slice(2);
const { ORIGIN, launchBrowser, serveStatic } = await import(pathToFileURL(lib).href);
const browser = await launchBrowser();
const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, colorScheme: "dark" });
await context.route(/\/(service-worker|sw)\.[^/]*js$/, (r) => r.fulfill({ status: 404, body: "" }));
await serveStatic(context, site);
await context.addInitScript(() => {
  window.documentPictureInPicture = {
    async requestWindow() {
      const frame = document.createElement("iframe");
      frame.id = "pip-stub";
      document.documentElement.append(frame);
      return frame.contentWindow;
    },
  };
});
const page = await context.newPage();
await page.goto(ORIGIN + route, { waitUntil: "load" });
await page.click(".bk-fab");
await page.waitForSelector(".bk-panel:not([hidden])");

const grip = await page.locator(".bk-grip").boundingBox();
const before = await page.locator(".bk-panel").boundingBox();
await page.mouse.move(grip.x + grip.width / 2, grip.y + grip.height / 2);
await page.mouse.down();
await page.mouse.move(grip.x - 40, grip.y + 30, { steps: 4 });
const dragged = await page.locator(".bk-panel").boundingBox();
await page.evaluate(() => {
  const bar = document.querySelector(".bk-bar");
  bar.dispatchEvent(new PointerEvent("pointercancel", { pointerId: 1, bubbles: true }));
});
await page.mouse.move(grip.x - 200, grip.y + 200, { steps: 4 });
const afterCancel = await page.locator(".bk-panel").boundingBox();
await page.mouse.up();

await page.click(".bk-popout");
await page.waitForFunction(() =>
  document.getElementById("pip-stub")?.contentDocument.querySelector(".bk-panel.bk--popped")
);
const popped = await page.evaluate(() => {
  const doc = document.getElementById("pip-stub").contentDocument;
  return {
    pageScheme: document.body.getAttribute("data-md-color-scheme"),
    bodyScheme: doc.body.getAttribute("data-md-color-scheme"),
    pageInk: getComputedStyle(document.body).getPropertyValue("--tb-ink").trim(),
    panelInk: getComputedStyle(doc.querySelector(".bk-panel")).getPropertyValue("--tb-ink").trim(),
  };
});
await page.click('.bk-order__btn[data-order="az"]');
const alphabetical = await page.evaluate(() => ({
  pressed: document.querySelector('.bk-order__btn[data-order="az"]').getAttribute("aria-pressed"),
  letters: [...document.querySelectorAll(".bk-content h2.bk-strand")].map((h) => h.textContent),
  names: [...document.querySelectorAll(".bk-content .bk-item__name")].map((n) => n.textContent),
  sections: document.querySelectorAll(".bk-content h3").length,
}));
await page.click('.bk-order__btn[data-order="topic"]');
const topical = await page.evaluate(() => ({
  pressed: document.querySelector('.bk-order__btn[data-order="topic"]').getAttribute("aria-pressed"),
  sections: document.querySelectorAll(".bk-content h3").length,
}));
await browser.close();
console.log(JSON.stringify({ before, dragged, afterCancel, popped, alphabetical, topical }));
"""


@pytest.fixture(scope="module")
def walk(tmp_path_factory) -> dict:
    node = shutil.which("node")
    if node is None or not BROWSER_LIB.is_file():
        pytest.skip("node or the compiled browser library is missing (run `node tools/build.mjs`)")
    if not (SITE / ROUTE.strip("/") / "index.html").is_file():
        pytest.skip("site/ is not built")
    script = tmp_path_factory.mktemp("booklet") / "walk.mjs"
    script.write_text(SCRIPT, encoding="utf-8")
    done = subprocess.run(
        [node, str(script), str(BROWSER_LIB), str(SITE), ROUTE],
        capture_output=True, text=True, check=False, timeout=240,
    )
    if done.returncode and "cannot find" in done.stderr.lower() and "playwright" in done.stderr.lower():
        pytest.skip(f"Playwright is not available: {done.stderr.strip()[:200]}")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_the_drag_moves_the_panel(walk):
    assert walk["dragged"]["x"] < walk["before"]["x"] - 20, walk


def test_a_cancelled_drag_lets_go_of_the_panel(walk):
    assert walk["afterCancel"]["x"] == walk["dragged"]["x"], (
        f"the panel kept following the pointer after pointercancel: {walk}"
    )
    assert walk["afterCancel"]["y"] == walk["dragged"]["y"], walk


def test_the_popped_out_panel_keeps_the_reader_palette(walk):
    popped = walk["popped"]
    assert popped["pageScheme"] == "slate"
    assert popped["bodyScheme"] == "slate", "the pop-out body has no scheme, so no palette tokens"
    assert popped["panelInk"], "the pop-out panel resolves no --tb-ink"
    assert popped["panelInk"] == popped["pageInk"], popped


def test_a_to_z_lists_every_item_once_in_order_under_letter_headings(walk):
    az = walk["alphabetical"]
    assert az["pressed"] == "true", az
    assert az["names"], "A to Z listed nothing"
    keys = [n.casefold() for n in az["names"]]
    assert keys == sorted(keys), f"the names are not in A to Z order: {az['names'][:12]}"
    assert az["letters"] == sorted(set(az["letters"])), az["letters"]
    assert az["sections"] == 0, "A to Z kept the topic section headings"


def test_by_topic_brings_the_sections_back(walk):
    assert walk["topical"]["pressed"] == "true", walk["topical"]
    assert walk["topical"]["sections"] > 0, walk["topical"]
