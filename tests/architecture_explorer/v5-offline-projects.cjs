"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

async function verifyOfflineProjects({
  cdp, evaluate, waitFor, waitForPaint, pressKey, evidencePath, pageUrl, collidingIds, standalone,
}) {
  const inPage = (func, ...args) => evaluate(`(${func})(...${JSON.stringify(args)})`);
  const activate = async (selector) => {
    await inPage((selector) => {
      const element = document.querySelector(selector);
      if (!element || !element.getClientRects().length) throw new Error(`Hidden or missing: ${selector}`);
      element.focus({ preventScroll: true });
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

  const viewBox = () => inPage(() => {
    const { x, y, width, height } = document.querySelector("#global-view-canvas").viewBox.baseVal;
    return { x, y, width, height };
  });
  const verifyFittedBounds = async () => {
    const clearance = await inPage(() => {
      const { canvas, bounds } = window.ARCHITECTURE_EXPLORER_GLOBAL_VIEW;
      const matrix = canvas.getScreenCTM();
      const start = new DOMPoint(bounds.x, bounds.y).matrixTransform(matrix);
      const end = new DOMPoint(bounds.x + bounds.width, bounds.y + bounds.height).matrixTransform(matrix);
      const left = document.querySelector("#back-button").getBoundingClientRect();
      const right = [...document.querySelectorAll(".floating-nav-right button")]
        .filter((button) => button.getClientRects().length)
        .map((button) => button.getBoundingClientRect().left);
      return { left: start.x - left.right, right: Math.min(...right) - end.x, top: start.y, bottom: innerHeight - end.y };
    });
    assert.ok(clearance.left >= 4 && clearance.right >= 4 && clearance.top >= -0.01 && clearance.bottom >= -0.01,
      `The fitted map must clear both navigation gutters: ${JSON.stringify(clearance)}`);
  };
  const verifyGestures = async (width) => {
    const start = await viewBox();
    const x = Math.round(width * 0.55);
    const y = 360;
    await cdp.send("Input.dispatchMouseEvent", { type: "mouseWheel", x, y, deltaX: 0, deltaY: -240 });
    await waitForPaint();
    const zoomed = await viewBox();
    assert.ok(zoomed.width < start.width, "A plain mouse wheel gesture must zoom in");

    const mouse = (type, offsetX, offsetY, button, buttons) => cdp.send("Input.dispatchMouseEvent", {
      type, x: x + offsetX, y: y + offsetY, button, buttons, clickCount: 1,
    });
    await mouse("mousePressed", 0, 0, "left", 1);
    await mouse("mouseMoved", 55, 40, "none", 1);
    await mouse("mouseReleased", 55, 40, "left", 0);
    const dragged = await viewBox();
    assert.ok(dragged.x < zoomed.x && dragged.y < zoomed.y);
    assert.equal(dragged.width, zoomed.width);
    assert.equal(await detail(), "", "Dragging across a target must leave its detail closed");

    await inPage(() => document.querySelector("#global-view-canvas").focus());
    await pressKey("ArrowRight");
    await pressKey("ArrowDown");
    const keyboardPan = await viewBox();
    assert.ok(keyboardPan.x > dragged.x && keyboardPan.y > dragged.y);
    await pressKey("-");
    assert.ok((await viewBox()).width > keyboardPan.width);
    await pressKey("+");
    assert.ok(Math.abs((await viewBox()).width - keyboardPan.width) < 0.01);
    await pressKey("0");
    assert.deepEqual(await viewBox(), start);
    await verifyFittedBounds();

    await cdp.send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 2 });
    const touch = (type, touchPoints) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints });
    const fingers = (spread, offsetY = 0) => [
      { x: x - spread, y: y + offsetY, id: 1 },
      { x: x + spread, y: y + offsetY, id: 2 },
    ];
    await touch("touchStart", [{ x, y, id: 1 }]);
    await touch("touchMove", [{ x: x - 48, y: y - 32, id: 1 }]);
    await touch("touchEnd", []);
    const touchPan = await viewBox();
    assert.ok(touchPan.x > start.x && touchPan.y > start.y);
    await touch("touchStart", fingers(35));
    await touch("touchMove", fingers(80, 25));
    await touch("touchEnd", []);
    assert.ok((await viewBox()).width < touchPan.width, "Spreading two fingers must zoom in");
    assert.equal(await detail(), "");
    assert.deepEqual(await evaluate("[scrollX, scrollY]"), [0, 0]);
    await cdp.send("Emulation.setTouchEmulationEnabled", { enabled: false });
    await pressKey("0");
    assert.deepEqual(await viewBox(), start);
  };

  const globalNode = (id) => `#global-view [data-node-id="${id}"]`;
  const focused = (selector) => inPage((selector) => document.activeElement.matches(selector), selector);
  const currentView = () => evaluate('document.querySelector("#breadcrumb .current").textContent');
  const verifyGlobalNavigation = async (project) => {
    const translate = project === "translate";
    const ancestor = translate || collidingIds ? "production-control" : "serializer";
    const child = translate ? "worker-launch-boundary" : "signer";
    const ancestorTitle = translate ? "生产调度与控制" : collidingIds ? "Collision destination" : "序列化与签名";
    const origin = await currentView();
    await evaluate("window.scrollTo(0, document.documentElement.scrollHeight)");
    const originScroll = await evaluate("scrollY");
    if (translate && !collidingIds) {
      const originNode = "#module-grid > .module-card:first-child";
      await inPage((selector) => document.querySelector(selector).focus({ preventScroll: true }), originNode);
      await pressKey("ContextMenu");
      assert.equal(await isVisible("#module-context-menu"), true);
      await evaluate("window.ARCHITECTURE_EXPLORER_GLOBAL_VIEW.open()");
      assert.equal(await isVisible("#module-context-menu"), false, "Opening the map clears the local context menu");
      await evaluate("window.ARCHITECTURE_EXPLORER_GLOBAL_VIEW.close()");
      assert.equal(await focused(originNode), true, "Public close restores the Node that opened the local menu");
      assert.equal(await evaluate("scrollY"), originScroll);
    }
    await activate("#global-view-button");
    assert.equal(await isVisible("#module-context-menu"), false, "Opening the map clears the local context menu");
    const fit = await viewBox();
    await verifyFittedBounds();
    await pressKey("+");
    await pressKey("ArrowLeft");
    await pressKey("ArrowDown");
    const beforeVisit = await viewBox();
    assert.notDeepEqual(beforeVisit, fit);
    await activate(globalNode(ancestor));
    assert.equal(await isVisible("#global-view"), false, "A single internal View must open directly");
    assert.equal(await currentView(), ancestorTitle);
    if (!collidingIds) {
      await activate(`[data-module-id="${child}"]`);
      assert.notEqual(await detail(), "", "Local activation of an ancestor still opens details");
      await closeDetail();
      await activate("#global-view-button");
      await pressKey("ArrowUp");
      const nestedViewport = await viewBox();
      assert.notDeepEqual(nestedViewport, beforeVisit);
      await activate(globalNode(child));
      assert.equal(await currentView(), origin);
      await activate("#back-button");
      assert.equal(await isVisible("#global-view"), true);
      assert.deepEqual(await viewBox(), nestedViewport);
      assert.equal(await focused(globalNode(child)), true);
      await activate("#back-button");
      assert.equal(await currentView(), ancestorTitle);
    }
    await activate("#back-button");
    assert.equal(await isVisible("#global-view"), true, "Back must revisit the actual global frame");
    assert.deepEqual(await viewBox(), beforeVisit);
    assert.equal(await focused(globalNode(ancestor)), true);

    if (translate && !collidingIds) {
      const multiple = globalNode("checkpoint-manifest-seal");
      await activate(multiple);
      assert.deepEqual(await inPage(() => [...document.querySelectorAll("#global-view-destinations button")]
        .map(({ textContent }) => textContent).sort()), ["Checkpoint 封存职责", "清单发布与恢复"]);
      await pressKey("Escape");
      await waitForPaint();
      assert.equal(await focused(multiple), true);
      await activate(multiple);
      await activate('#global-view-destinations [data-view-id="checkpoint-manifest-publication-internal"]');
      assert.equal(await currentView(), "清单发布与恢复");
      await activate("#back-button");
      assert.deepEqual(await viewBox(), beforeVisit);
      assert.equal(await focused(multiple), true);
    } else if (!collidingIds) {
      await pressKey("0");
      await clickTarget(globalNode("hmac-algorithm"));
      assert.match(await detail(), /HMACAlgorithm/);
      assert.match(await detail(), /src\/itsdangerous\/signer\.py/);
      await closeDetail();
      assert.equal(await focused(globalNode("hmac-algorithm")), true);
    }

    await activate("#back-button");
    assert.equal(await currentView(), origin);
    assert.equal(await evaluate("scrollY"), originScroll);
    assert.equal(await focused("#global-view-button"), true);
    await activate("#global-view-button");
    assert.deepEqual(await viewBox(), fit, "A new visit starts with a fresh fit");
    await activate("#home-button");
    assert.equal(await isVisible("#global-view"), false);
    assert.equal(await isVisible("#back-button"), false);
    assert.equal(await evaluate('document.querySelectorAll("#breadcrumb .crumb").length'), 1);
  };

  const verifyNearestAncestor = async () => {
    const extraction = '[data-module-id="document-package-extraction"]';
    const locatedIR = '[data-module-id="v4-t07-located-document-ir"]';
    await activate('[data-module-id="document-understanding"]');
    await activate(extraction);
    const extractionTitle = await currentView();
    await evaluate("window.scrollTo(0, document.documentElement.scrollHeight)");
    const extractionScroll = await evaluate("scrollY");
    await activate("#global-view-button");
    await pressKey("+");
    const viewport = await viewBox();
    await activate(globalNode("document-package-extraction"));
    await activate(locatedIR);
    await activate(locatedIR);
    assert.match(await detail(), /回看 DOCX 定位的来源/);
    await activate(".view-navigation-link");
    await waitForPaint();
    assert.equal(await currentView(), extractionTitle);
    assert.equal(await focused(locatedIR), true, "The nearest repeated ancestor receives the local return focus");
    await activate("#back-button");
    assert.equal(await isVisible("#global-view"), true);
    assert.deepEqual(await viewBox(), viewport);
    assert.equal(await focused(globalNode("document-package-extraction")), true);
    await activate(globalNode("document-translation-view"));
    await activate(locatedIR);
    await activate(".view-navigation-link");
    assert.equal(await currentView(), extractionTitle);
    assert.equal(await evaluate("scrollY"), extractionScroll);
    assert.equal(await focused("#global-view-button"), true);
    await activate("#home-button");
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
  if (!standalone) assert.equal(selectorInk, "rgb(40, 51, 38)");
  const projects = [];
  const widths = standalone ? [1440, 428] : collidingIds ? [1440, 480] : [1440, 960, 480, 428];
  const projectIds = standalone ? ["translate"] : ["translate", "itsdangerous"];
  for (const width of widths) {
    await cdp.send("Emulation.setDeviceMetricsOverride", { width, height: 900, mobile: false, deviceScaleFactor: 1 });
    assert.equal(await evaluate("innerWidth"), width);
    assert.equal(await evaluate("navigator.onLine"), false);
    if (!standalone) await capture(`selector-${width}.png`);
    for (const project of projectIds) {
      if (!standalone) {
        await activate(`[data-project-id="${project}"]`);
        await readyAt(new URL(`${project}/index.html`, pageUrl).href);
      }
      assert.equal(await isVisible("#load-error"), false);
      const rootScrolled = !collidingIds && !standalone && await checkNavigation(true);
      const selectorTop = () => evaluate('document.querySelector("#project-selector-button").getBoundingClientRect().top');
      const selectorY = await selectorTop();
      assert.equal(await isVisible("#global-view-button"), true);
      await inPage(() => document.querySelector("#home-button").focus({ preventScroll: true }));
      await pressKey("Tab");
      assert.equal(await focused("#global-view-button"), true);
      await pressKey("Enter");
      if (!standalone) assert.equal(await selectorTop(), selectorY, "Selector must stay at the same height when opening the full map");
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
        assert.deepEqual(graphInk, [standalone ? "rgb(40, 51, 38)" : selectorInk]);
        const surface = await inPage(() => {
          const canvas = document.querySelector("#global-view-canvas");
          const canvasStyle = getComputedStyle(canvas);
          return {
            perimeter: {
              color: canvasStyle.backgroundColor,
              image: canvasStyle.backgroundImage,
              hasArtwork: Boolean(canvas.querySelector("image")),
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
          image: [
            "radial-gradient(43% 35% at 92% 5%, rgb(252, 244, 247), rgba(0, 0, 0, 0) 100%)",
            "radial-gradient(31% 42% at 100% 18%, rgb(252, 247, 239), rgba(0, 0, 0, 0) 100%)",
            "none",
          ].join(", "),
          hasArtwork: false,
        });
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
        const { left, top, width, height } = canvas.getBoundingClientRect();
        return left === 0 && top === 0 && width === innerWidth && height === innerHeight
          && canvas.getAttribute("aria-label")
          && !document.querySelector("#global-view header")?.getClientRects().length
          && !document.querySelector("#breadcrumb").getClientRects().length
          && getComputedStyle(document.querySelector("#back-button")).visibility === "visible"
          && getComputedStyle(document.querySelector("#home-button")).visibility === "visible"
          && getComputedStyle(document.querySelector("#global-view-button")).visibility === "visible";
      }), "The immersive canvas must fill the viewport under the shared navigation");
      await verifyFittedBounds();
      const canvasFocus = await inPage(() => {
        const canvas = document.querySelector("#global-view-canvas");
        const eye = document.querySelector("#global-view-button");
        const { outlineStyle, outlineWidth } = getComputedStyle(eye);
        return {
          active: canvas.matches(":focus-visible"),
          canvasOutline: getComputedStyle(canvas).outlineStyle,
          eyeOutline: outlineStyle !== "none" && parseFloat(outlineWidth) > 0,
        };
      });
      assert.deepEqual(canvasFocus, { active: true, canvasOutline: "none", eyeOutline: true },
        "Keyboard focus on the canvas must be visible at the eye control");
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
      if (!collidingIds) {
        await verifyGestures(width);
        await capture(`${project}-global-${width}.png`);
      }
      await clickTarget("#back-button");
      await cdp.send("Input.dispatchMouseEvent", { type: "mouseMoved", x: 0, y: 0 });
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
        await activate("#back-button");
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
        await activate("#back-button");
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
        await activate("#back-button");
        assert.equal(await isVisible('[data-module-id="hmac-algorithm"]'), true);
      }
      if (!collidingIds) {
        if (project === "translate") {
          await activate("#home-button");
          await activate('[data-module-id="production-control"]');
          await activate('[data-module-id="state-and-control-decisions"]');
          assert.match(await detail(), /中断后，怎么知道下一张工单/);
          const visibleReading = await inPage(() => document.querySelector(".node-reading").innerText);
          assert.match(visibleReading, /从第一张开始[\s\S]*类比：像按一张名单[\s\S]*关键条件/);
          assert.doesNotMatch(visibleReading, /术语解释/);
          assert.match(await detail(), /B、A/);
          assert.match(await detail(), /讲解审核：待审核/);
          assert.equal(await inPage(() => document.querySelector("#relationship-detail").scrollTop), 0);
          assert.equal(await inPage(() => document.querySelector(".reading-evidence").open), false);
          await capture(`translate-recovery-reading-${width}.png`);
          await activate(".reading-technical summary");
          assert.equal(await isVisible(".reading-technical p"), true);
          await clickTarget(".reading-evidence summary");
          assert.equal(await inPage(() => document.querySelector(".reading-evidence").open), true);
          assert.match(await detail(), /SEALED_CHECKPOINT_SELECTION_PREFIX_MISMATCH/);
          assert.match(await detail(), /CHECKPOINT_FINAL_QA_NOT_SEALED/);
          assert.match(await detail(), /next_logical_work_order_id/);
          const sourceButton = ".reading-evidence .browse-definitions";
          await activate(sourceButton);
          assert.match(await detail(), /rebuild_production_campaign_state\.py/);
          await activate(".definition-back");
          await waitForPaint();
          assert.equal(await inPage(() => document.querySelector(".reading-evidence").open), true);
          assert.equal(await focused(sourceButton), true);
          await closeDetail();
          await activate("#home-button");
          await activate('[data-module-id="production-evidence"]');
          await activate('[data-module-id="checkpoint-manifest-seal"]');
          await activate('[data-module-id="sealed-checkpoint-manifest-projection"]');
          await activate('[data-module-id="sealed-checkpoint-manifest-projection"]');
          assert.match(await detail(), /恢复时，靠什么认定工单已完成/);
          assert.equal(await inPage(() => document.querySelector(".reading-terms").open), false);
          await activate(".reading-terms summary");
          assert.equal(await inPage(() => document.querySelector(".reading-terms").open), true);
          assert.match(await detail(), /Checkpoint（检查点）/);
          assert.match(await detail(), /哈希是根据文件内容算出的指纹/);
          await closeDetail();
          await activate("#home-button");
          await activate('[data-module-id="production-control"]');
          await activate('[data-module-id="worker-launch-boundary"]');
        } else {
          await activate('[data-module-id="signer"]');
          const visibleReading = await inPage(() => document.querySelector(".node-reading").innerText);
          assert.match(visibleReading, /Signer 怎么核对取回的数据/);
          assert.match(visibleReading, /Signer 是应用用来给数据附上校验值的工具[\s\S]*类比：想象有一枚专用章[\s\S]*没指定算法时用 HMAC[\s\S]*关键条件[\s\S]*例子[\s\S]*术语解释[\s\S]*工程解释[\s\S]*源码 Evidence/);
          assert.doesNotMatch(visibleReading, /公钥数字签名用私钥生成/);
          assert.match(await detail(), /讲解审核：待审核/);
          assert.equal(await inPage(() => document.querySelector("#relationship-detail").scrollTop), 0);
          await capture(`itsdangerous-signer-reading-${width}.png`);
          await activate(".reading-terms summary");
          assert.equal(await inPage(() => document.querySelector(".reading-terms").open), true);
          assert.match(await inPage(() => document.querySelector(".node-reading").innerText), /HMAC 是一种消息认证码[\s\S]*公钥数字签名用私钥生成[\s\S]*加密则用于隐藏数据内容/);
          assert.match(await detail(), /候选关系/);
          assert.match(await detail(), /当前页面未列出与此对象直接关联的正式关系/);
          await clickTarget(".reading-evidence summary");
          assert.match(await detail(), /signer-default-algorithm/);
          assert.match(await detail(), /signer-signature/);
          assert.match(await detail(), /signer-verify-and-unsign/);
          assert.match(await detail(), /signing-algorithm-verify/);
          assert.match(await detail(), /hmac-signature/);
          await closeDetail();
        }
        if (!standalone) {
          const localScrolled = await checkNavigation(false);
          assert.ok(rootScrolled || localScrolled, `${project} fixture must actually scroll at ${width}px`);
        }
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
      await verifyGlobalNavigation(project);
      if (!collidingIds && project === "translate") await verifyNearestAncestor();
      const assets = await inPage(() => [...document.querySelectorAll("script[src],link[rel=stylesheet]")]
        .map((element) => new URL(element.src || element.href).protocol));
      assert.deepEqual(assets, ["file:", "file:", "file:", "file:", "file:"]);
      if (!standalone) {
        await activate("#project-selector-button");
        await readyAt(pageUrl);
        if (!collidingIds) {
          await activate(`[data-project-id="${project}"]`);
          await readyAt(new URL(`${project}/index.html`, pageUrl).href);
          await clickTarget("#project-selector-button");
          await readyAt(pageUrl);
        }
      }
      projects.push({ project, width });
    }
  }
  const expectedAssets = standalone ? ["explorer-data.js"]
    : projectIds.map((project) => `${project}/explorer-data.js`);
  for (const asset of expectedAssets) assert.ok(requestedURLs.includes(new URL(asset, pageUrl).href));
  const networkRequests = requestedURLs.filter((url) => /^https?:/.test(url));
  assert.deepEqual(networkRequests, []);
  fs.writeFileSync(evidencePath, JSON.stringify({
    offline: true, browser: await cdp.send("Browser.getVersion"), projects, networkRequests,
  }, null, 2));
}

module.exports = { verifyOfflineProjects };
