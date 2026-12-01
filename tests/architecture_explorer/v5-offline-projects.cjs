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
  const clickTarget = async (selector, lineFraction = null) => {
    const { x, y } = await inPage((selector, lineFraction) => {
      const label = document.querySelector(selector);
      label.scrollIntoView({ block: "center" });
      if (lineFraction !== null) {
        const point = label.getPointAtLength(label.getTotalLength() * lineFraction);
        const screen = point.matrixTransform(label.getScreenCTM());
        return { x: screen.x, y: screen.y };
      }
      const { left, top, width, height } = label.getBoundingClientRect();
      return { x: left + width / 2, y: top + height / 2 };
    }, selector, lineFraction);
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

  const checkNavigation = async (root) => {
    const right = ["#home-button", "#global-view-button", "#project-selector-button"];
    const positions = (selectors) => inPage((selectors) => selectors.map((selector) => {
      const button = document.querySelector(selector);
      if (!button?.getClientRects().length) return null;
      const { x, y, width, height } = button.getBoundingClientRect();
      const style = getComputedStyle(button);
      return { x, y, width, height, color: style.color, radius: style.borderRadius };
    }), selectors);
    const selectors = [...right, "#back-button"];
    const before = await positions(selectors);
    const [home, eye, selector, back] = before;
    assert.ok(home && eye && selector, "Home, global view and project selector must be visible together");
    assert.equal(Boolean(back), !root);
    assert.equal(home.x, eye.x);
    assert.equal(eye.x, selector.x);
    assert.ok(eye.y > home.y + home.height && selector.y > eye.y + eye.height);
    for (const item of [eye, selector, ...(back ? [back] : [])]) {
      assert.deepEqual([item.width, item.height, item.color, item.radius],
        [home.width, home.height, home.color, home.radius]);
    }
    if (back) assert.ok(back.x < home.x && back.y === home.y);
    const content = await inPage(() => {
      const { left, right } = document.querySelector("main").getBoundingClientRect();
      return { left, right };
    });
    assert.ok(content.right < home.x, "The right column must stay outside View content");
    if (back) assert.ok(back.x + back.width < content.left);
    await evaluate("window.scrollTo(0, document.documentElement.scrollHeight)");
    assert.deepEqual(await positions(selectors), before, "Navigation must stay together while scrolling");
    const scrolled = await evaluate("scrollY > 0");
    await evaluate("window.scrollTo(0, 0)");
    assert.equal(await inPage(() => {
      const button = document.querySelector("#project-selector-button");
      return button.tagName === "BUTTON" && button.innerText.trim() === ""
        && button.getAttribute("aria-label") === "返回项目选择"
        && Boolean(button.querySelector('svg[aria-hidden="true"]'));
    }), true);
    for (const id of right) {
      assert.equal(await inPage((id) => {
        const button = document.querySelector(id);
        const tooltip = button.querySelector('[role="tooltip"]');
        button.focus({ preventScroll: true });
        const shown = getComputedStyle(tooltip).visibility === "visible";
        button.blur();
        return shown && tooltip.textContent === button.getAttribute("aria-label");
      }, id), true, `${id} must show its accessible name on keyboard focus`);
    }
    await cdp.send("Input.dispatchMouseEvent", {
      type: "mouseMoved", x: selector.x + selector.width / 2, y: selector.y + selector.height / 2,
    });
    assert.equal(await evaluate('getComputedStyle(document.querySelector("#project-selector-button [role=tooltip]")).visibility'), "visible");
    await cdp.send("Input.dispatchMouseEvent", { type: "mouseMoved", x: 0, y: 0 });
    return scrolled;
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
  const selectorInk = await inPage(() => getComputedStyle(document.querySelector("h1")).color);
  assert.equal(selectorInk, "rgb(40, 51, 38)");
  const projects = [];
  const widths = collidingIds ? [1440, 480] : [1440, 960, 480, 428];
  for (const width of widths) {
    await cdp.send("Emulation.setDeviceMetricsOverride", { width, height: 900, mobile: false, deviceScaleFactor: 1 });
    assert.equal(await evaluate("innerWidth"), width);
    assert.equal(await evaluate("navigator.onLine"), false);
    await capture(`selector-${width}.png`);
    for (const project of ["translate", "itsdangerous"]) {
      await activate(`[data-project-id="${project}"]`);
      await readyAt(new URL(`${project}/index.html`, pageUrl).href);
      assert.equal(await isVisible("#load-error"), false);
      const rootScrolled = !collidingIds && await checkNavigation(true);
      const selectorTop = () => evaluate('document.querySelector("#project-selector-button").getBoundingClientRect().top');
      const selectorY = await selectorTop();
      assert.equal(await isVisible("#global-view-button"), true);
      await activate("#global-view-button");
      assert.equal(await selectorTop(), selectorY, "Selector must stay at the same height when opening the full map");
      assert.equal(await isVisible("#global-view"), true);
      if (!collidingIds) {
        const graph = await inPage(() => {
          const { canvas, projection } = window.ARCHITECTURE_EXPLORER_GLOBAL_VIEW;
          return {
            nodes: [...canvas.querySelectorAll("[data-node-id]")].map((node) => node.dataset.nodeId).sort(),
            expectedNodes: [...new Set(Object.values(projection.view_index).flatMap(
              (view) => view.appearances.map(({ node_id }) => node_id),
            ))].sort(),
            relationships: [...canvas.querySelectorAll("[data-relationship-id]")]
              .map((edge) => edge.dataset.relationshipId).sort(),
            expectedRelationships: Object.keys(projection.relationship_index).sort(),
            hasIndex: document.querySelector("#global-view").textContent.includes("查看全图关系列表"),
          };
        });
        assert.deepEqual(graph.nodes, graph.expectedNodes);
        assert.deepEqual(graph.relationships, graph.expectedRelationships);
        assert.equal(graph.hasIndex, false);
        const graphInk = await inPage(() => {
          const canvas = document.querySelector("#global-view-canvas");
          return [...new Set([
            ...[...canvas.querySelectorAll(".global-node-name")].map((node) => getComputedStyle(node).color),
            ...[...canvas.querySelectorAll(".global-relation-label, .global-relation-label tspan")]
              .map((label) => getComputedStyle(label).fill),
          ])];
        });
        assert.deepEqual(graphInk, [selectorInk]);
        const surface = await inPage(async () => {
          const canvas = document.querySelector("#global-view-canvas");
          const canvasStyle = getComputedStyle(canvas);
          const background = canvas.querySelector("image");
          let artwork = null;
          let artworkBounds = null;
          if (background) {
            const url = new URL(background.href.baseVal, document.baseURI);
            const image = new Image();
            image.src = url.href;
            await image.decode();
            const style = getComputedStyle(background);
            const { x, y, width, height } = background.getBBox();
            artworkBounds = { x, y, width, height };
            artwork = {
              source: url.protocol + url.pathname.split("/").at(-1),
              intrinsicSize: [image.naturalWidth, image.naturalHeight],
              pointerEvents: style.pointerEvents,
              decorative: background.getAttribute("aria-hidden") === "true",
              focusable: background.hasAttribute("tabindex"),
              behindGraph: background.nextElementSibling.id === "global-view-zones",
            };
          }
          const { x, y, width, height } = canvas.viewBox.baseVal;
          return {
            artworkBounds,
            fitBounds: [x, y, width, height],
            perimeter: {
              color: canvasStyle.backgroundColor,
              fixedImages: canvasStyle.backgroundImage,
              artwork,
            },
            zones: [...document.querySelectorAll("#global-view-zones .global-zone")].map((zone) => {
              const style = getComputedStyle(zone);
              return {
                background: style.backgroundColor,
                gradients: style.backgroundImage,
                shadow: style.boxShadow,
                decoration: getComputedStyle(zone, "::after").content,
                border: style.borderTopColor,
              };
            }),
          };
        });
        assert.deepEqual(surface.perimeter, {
          color: "rgb(255, 254, 252)",
          fixedImages: "none",
          artwork: {
            source: "file:global-view-watercolor.jpg", intrinsicSize: [1638, 922],
            pointerEvents: "none", decorative: true, focusable: false, behindGraph: true,
          },
        });
        const { x, y, width: artWidth, height: artHeight } = surface.artworkBounds;
        assert.deepEqual([x, y, artWidth, artHeight], surface.fitBounds, "Fit must show the full corner-to-corner artwork");
        assert.ok(Math.abs(artWidth / artHeight - 1638 / 922) < 0.00001, "Fit must preserve the photo's aspect ratio");
        assert.equal(surface.zones.length, project === "translate" ? 7 : 1);
        for (const zone of surface.zones) {
          assert.deepEqual(zone, {
            background: "rgb(255, 255, 255)", gradients: "none", shadow: "none",
            decoration: "none", border: "rgb(237, 241, 233)",
          });
        }
        const card = await inPage((id) => {
          const node = document.querySelector(`#global-view [data-node-id="${id}"]`);
          const box = node.getBBox();
          const face = node.querySelector("rect");
          return {
            x: box.x, y: box.y, name: node.textContent.trim(),
            border: getComputedStyle(face).stroke,
          };
        }, project === "translate" ? "translation-execution" : "serializer");
        assert.equal(card.name, project === "translate" ? "翻译执行与模型接入" : "Serializer");
        assert.equal(card.border, "rgb(146, 152, 63)");
        if (project === "translate") assert.deepEqual([card.x, card.y], [253, 195]);
        const blockedLabels = await inPage(() => [...document.querySelectorAll("#global-view .global-relation-label")]
          .flatMap((label) => {
            const box = label.getBoundingClientRect();
            const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
            const owner = label.closest("[data-relationship-id]");
            return hit === owner.querySelector(".global-label-hit") ? [] : [owner.dataset.relationshipId];
          }));
        assert.deepEqual(blockedLabels, [], "Each visible relationship name must receive its own pointer hit");
        assert.equal(await inPage(() => getComputedStyle(
          document.querySelector("#global-view .global-relation-label"),
        ).fontWeight), "650");
      }
      assert.ok(await inPage(() => {
        const canvas = document.querySelector("#global-view-canvas");
        const { x, y, width, height } = canvas.viewBox.baseVal;
        const nodes = [...canvas.querySelectorAll("[data-node-id]")];
        const count = new Set(nodes.map((entry) => entry.dataset.nodeId)).size;
        return nodes.length > 0 && count === nodes.length && nodes.every((entry) => {
          const box = entry.getBBox();
          return box.x >= x && box.y >= y && box.x + box.width <= x + width && box.y + box.height <= y + height;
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
        const edge = `#global-view [data-relationship-id="${relation}"]`;
        const route = await inPage((edge) => {
          const group = document.querySelector(edge);
          const path = group.querySelector("path");
          const start = path.getPointAtLength(0);
          const end = path.getPointAtLength(path.getTotalLength());
          const label = group.querySelector("text");
          return {
            start: [start.x, start.y], end: [end.x, end.y],
            label: [Number(label.getAttribute("x")), Number(label.getAttribute("y"))],
            name: label.textContent,
          };
        }, edge);
        assert.deepEqual(route, {
          start: [253, 2112], end: [253, 233], label: [217, 1172.5], name: "进程启动",
        });
        await capture(`translate-full-map-${width}.png`);
        await clickTarget(`${edge} path`, .23);
        assert.match(await detail(), /当前有效/);
        assert.match(await detail(), /Supervisor/);
        assert.match(await detail(), /批准范围/);
        const lineDetail = await detail();
        await closeDetail();
        await clickTarget(`${edge} text`);
        assert.equal(await detail(), lineDetail);
        await closeDetail();
        const shared = "#global-view .global-trunk";
        assert.equal(await inPage((shared) => document.querySelectorAll(shared).length, shared), 3);
        const wrappedName = await inPage(() => [...document.querySelectorAll(
          '[data-relationship-id="candidate-collaboration:checkpoint-final-qa-evidence-to-release-membership-derivation"] text tspan',
        )].map((row) => row.textContent.trim()));
        assert.deepEqual(wrappedName, ["最终 QA 工件", "提供发布成员依据"]);
        const branch = '#global-view [data-relationship-id="candidate-collaboration:v4-t07-d050-exact-binding-to-request"]';
        await clickTarget(`${branch} path`, .25);
        const branchDetail = await detail();
        assert.match(branchDetail, /精确证据进入请求/);
        assert.match(branchDetail, /未审核/);
        await closeDetail();
        await clickTarget(`${branch} text`);
        assert.equal(await detail(), branchDetail);
        await closeDetail();
        const trunk = `${shared}[data-target-node-id="v4-t07-calibration-request"]`;
        await clickTarget(`${trunk} path`, .55);
        const chooser = "#global-trunk-chooser";
        const choices = await inPage((chooser) => [...document.querySelectorAll(`${chooser}[open] li button`)]
          .map((button) => button.firstElementChild.textContent), chooser);
        assert.deepEqual(choices, ["精确证据进入请求", "视图片段进入请求"]);
        await capture(`translate-shared-relationship-${width}.png`);
        await clickTarget(`${chooser} li:first-child button`);
        assert.equal(await detail(), branchDetail);
        await closeDetail();
        await activate(trunk);
        await activate(`${chooser} li:last-child button`);
        assert.match(await detail(), /视图片段进入请求/);
        assert.notEqual(await detail(), branchDetail);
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
        await clickTarget('#global-view [data-relationship-id="serializer-signs-with-signer"] text');
        assert.match(await detail(), /Serializer → Signer/);
        assert.match(await detail(), /未审核/);
        assert.match(await detail(), /src\/itsdangerous\/serializer\.py:311[–-]318/);
        const labelDetail = await detail();
        await closeDetail();
        await clickTarget('#global-view [data-relationship-id="serializer-signs-with-signer"] path', .25);
        assert.equal(await detail(), labelDetail);
        await closeDetail();
        await activate("#global-view-back");
        assert.equal(await isVisible('[data-module-id="hmac-algorithm"]'), true);
      }
      if (!collidingIds) {
        const localScrolled = await checkNavigation(false);
        assert.ok(rootScrolled || localScrolled, `${project} fixture must actually scroll at ${width}px`);
        await capture(`${project}-navigation-${width}.png`);
        const route = project === "translate"
          ? ['[data-module-id="production-control"]', '[data-module-id="worker-launch-boundary"]']
          : ['[data-module-id="serializer"]', '[data-module-id="signer"]'];
        const breadcrumbCount = () => evaluate('document.querySelectorAll(".breadcrumb .crumb").length');
        const depth = await breadcrumbCount();
        await activate("#back-button");
        await waitForPaint();
        assert.equal(await breadcrumbCount(), depth - 1);
        await activate("#home-button");
        assert.equal(await breadcrumbCount(), 1);
        for (const node of route) await activate(node);
      }
      const assets = await inPage(() => [...document.querySelectorAll("script[src],link[rel=stylesheet]")]
        .map((element) => new URL(element.src || element.href).protocol));
      assert.deepEqual(assets, ["file:", "file:", "file:", "file:", "file:"]);
      await activate("#project-selector-button");
      await readyAt(pageUrl);
      if (!collidingIds) {
        await activate(`[data-project-id="${project}"]`);
        await readyAt(new URL(`${project}/index.html`, pageUrl).href);
        await clickTarget("#project-selector-button");
        await readyAt(pageUrl);
      }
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
