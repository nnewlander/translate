"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

async function verifyOfflineProjects({
  cdp, evaluate, waitFor, waitForPaint, pressKey, evidencePath, pageUrl, collidingIds,
}) {
  const inPage = (func, ...args) => evaluate(`(${func})(...${JSON.stringify(args)})`);
  const activate = async (selector) => {
    await inPage((selector) => {
      const element = document.querySelector(selector);
      if (!element || !element.getClientRects().length) throw new Error(`Hidden or missing: ${selector}`);
      element.focus();
    }, selector);
    await pressKey("Enter");
  };
  const clickLabel = async (selector) => {
    const { x, y } = await inPage((selector) => {
      const label = document.querySelector(selector);
      label.scrollIntoView({ block: "center" });
      const { left, top, width, height } = label.getBoundingClientRect();
      return { x: left + width / 2, y: top + height / 2 };
    }, selector);
    for (const type of ["mousePressed", "mouseReleased"]) {
      await cdp.send("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1 });
    }
  };
  const capture = async (name) => {
    if (collidingIds) return;
    const image = await cdp.send("Page.captureScreenshot", { format: "png" });
    fs.writeFileSync(path.join(path.dirname(evidencePath), name), Buffer.from(image.data, "base64"));
  };
  const readyAt = async (url) => {
    const expected = JSON.stringify(url);
    await waitFor(`location.href === ${expected} && document.readyState === 'complete'`, `Navigation failed: ${url}`);
  };
  const isVisible = (selector) => inPage((selector) => Boolean(document.querySelector(selector)?.getClientRects().length), selector);
  const detail = () => inPage(() => {
    const panel = document.querySelector("#relationship-detail");
    return panel.open ? panel.textContent : "";
  });
  const closeDetail = async () => {
    await pressKey("Escape");
    await waitFor("!document.querySelector('#relationship-detail').open", "Evidence detail did not close");
    await waitForPaint();
  };

  const requestedURLs = [];
  cdp.on("Network.requestWillBeSent", ({ request }) => requestedURLs.push(request.url));
  await cdp.send("Network.enable");
  await cdp.send("Network.setBlockedURLs", { urls: ["http://*", "https://*"] });
  await cdp.send("Network.emulateNetworkConditions", {
    offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0,
  });
  await cdp.send("Page.navigate", { url: pageUrl });
  await readyAt(pageUrl);
  const projects = [];
  for (const width of [1440, 480]) {
    await cdp.send("Emulation.setDeviceMetricsOverride", { width, height: 900, mobile: false, deviceScaleFactor: 1 });
    assert.equal(await evaluate("innerWidth"), width);
    assert.equal(await evaluate("navigator.onLine"), false);
    await capture(`selector-${width}.png`);
    for (const project of ["translate", "itsdangerous"]) {
      await activate(`[data-project-id="${project}"]`);
      await readyAt(new URL(`${project}/index.html`, pageUrl).href);
      assert.equal(await isVisible("#load-error"), false);
      assert.equal(await isVisible("#global-view-button"), true);
      await activate("#global-view-button");
      assert.equal(await isVisible("#global-view"), true);
      assert.ok(await inPage(() => {
        const canvas = document.querySelector("#global-view-canvas");
        const { width, height } = canvas.viewBox.baseVal;
        const nodes = [...canvas.querySelectorAll("[data-node-id]")];
        const count = new Set(nodes.map((entry) => entry.dataset.nodeId)).size;
        return nodes.length > 0 && count === nodes.length && nodes.every((entry) => {
          const box = entry.getBBox();
          return box.x >= 0 && box.y >= 0 && box.x + box.width <= width && box.y + box.height <= height;
        });
      }), "Visible full map must fit the first viewBox and render each Node once");
      await activate("#global-view-back");
      if (collidingIds) {
        await activate('[data-module-id="production-control"]');
        if (project === "translate") {
          assert.match(await evaluate('document.querySelector(".breadcrumb").textContent'), /生产调度与控制/);
          await activate('[data-module-id="worker-launch-boundary"]');
          await activate('[data-module-id="worker-launch-boundary"]');
          assert.match(await detail(), /Worker 启动边界/);
          assert.match(await detail(), /scripts\/production\/production_campaign_supervisor\.ps1/);
        } else {
          assert.match(await evaluate('document.querySelector(".breadcrumb").textContent'), /Collision destination/);
          await activate('[data-module-id="worker-launch-boundary"]');
          assert.match(await detail(), /Collision leaf/);
          assert.match(await detail(), /fixture\/observations\.py:1[–-]2/);
          assert.doesNotMatch(await detail(), /production_campaign_supervisor/);
        }
        assert.match(await detail(), /evidence:sha256:1eddc71f14cd226542bc4e6da258d6522db36cb9d5d2106052f10605022c851a/);
        await closeDetail();
        await activate("#global-view-button");
        await activate('#global-view [data-relationship-id="relationship:production-control:launches:translation-execution"]');
        if (project === "translate") {
          assert.match(await detail(), /当前有效/);
          assert.doesNotMatch(await detail(), /Collision/);
        } else {
          assert.match(await detail(), /Collision scope → Collision leaf/);
          assert.match(await detail(), /未审核/);
          assert.doesNotMatch(await detail(), /当前有效/);
        }
        await closeDetail();
        await activate("#global-view-back");
      } else if (project === "translate") {
        assert.equal(await evaluate("document.querySelectorAll('#module-grid .module-card').length"), 7);
        await activate('[data-module-id="production-control"]');
        await activate('[data-module-id="worker-launch-boundary"]');
        const relation = "relationship:production-control:launches:translation-execution";
        await activate("#global-view-button");
        assert.equal(await isVisible("#global-view"), true);
        await activate(`#global-view [data-relationship-id="${relation}"]`);
        assert.match(await detail(), /当前有效/);
        assert.match(await detail(), /Supervisor/);
        assert.match(await detail(), /批准范围/);
        await closeDetail();
        await activate("#global-view-back");
        assert.equal(await isVisible('[data-module-id="worker-production-entry-guard"]'), true);
      } else {
        await activate('[data-module-id="serializer"]');
        await activate('[data-module-id="signer"]');
        await activate('[data-module-id="hmac-algorithm"]');
        assert.match(await detail(), /Source Fact/);
        assert.match(await detail(), /src\/itsdangerous\/signer\.py:62[–-]65/);
        await closeDetail();
        await activate("#global-view-button");
        assert.equal(await isVisible("#global-view"), true);
        await capture(`itsdangerous-full-map-${width}.png`);
        await clickLabel('#global-view [data-relationship-id="serializer-signs-with-signer"] text');
        assert.match(await detail(), /Serializer → Signer/);
        assert.match(await detail(), /未审核/);
        assert.match(await detail(), /src\/itsdangerous\/serializer\.py:311[–-]318/);
        await closeDetail();
        await activate("#global-view-back");
        assert.equal(await isVisible('[data-module-id="hmac-algorithm"]'), true);
      }
      const assets = await inPage(() => [...document.querySelectorAll("script[src],link[rel=stylesheet]")]
        .map((element) => new URL(element.src || element.href).protocol));
      assert.deepEqual(assets, ["file:", "file:", "file:", "file:"]);
      await activate("#project-selector-link");
      await readyAt(pageUrl);
      projects.push({ project, width });
    }
  }
  assert.ok(requestedURLs.some((url) => url.endsWith("/translate/explorer-data.js")));
  assert.ok(requestedURLs.some((url) => url.endsWith("/itsdangerous/explorer-data.js")));
  const networkRequests = requestedURLs.filter((url) => /^https?:/.test(url));
  assert.deepEqual(networkRequests, []);
  fs.writeFileSync(evidencePath, JSON.stringify({
    offline: true, browser: await cdp.send("Browser.getVersion"), projects, networkRequests,
  }, null, 2));
}

module.exports = { verifyOfflineProjects };
