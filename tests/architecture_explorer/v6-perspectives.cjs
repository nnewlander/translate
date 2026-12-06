"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

async function verifyPerspectives({ cdp, evaluate, waitFor, waitForPaint, pressKey, evidencePath, pageUrl, trusted = false }) {
  const inPage = (func, ...args) => evaluate(`(${func})(...${JSON.stringify(args)})`);
  const focus = (selector) => inPage((selector) => document.querySelector(selector).focus(), selector);
  const focused = (selector) => inPage((selector) => document.activeElement.matches(selector), selector);
  const activate = async (selector) => { await focus(selector); await pressKey("Enter"); };
  const mouse = (type, x, y, extra = {}) => cdp.send("Input.dispatchMouseEvent", { type, x, y, ...extra });
  const clickPoint = async ({ x, y }) => {
    for (const type of ["mousePressed", "mouseReleased"]) {
      await mouse(type, x, y, { button: "left", clickCount: 1 });
    }
  };
  const click = async (selector, fraction = null) => {
    await waitFor(`document.querySelector(${JSON.stringify(selector)})`, `Mouse target ${selector}`);
    await clickPoint(await inPage((selector, fraction) => {
      const element = document.querySelector(selector);
      if (fraction !== null) {
        const point = element.getPointAtLength(fraction * element.getTotalLength())
          .matrixTransform(element.getScreenCTM());
        return { x: point.x, y: point.y };
      }
      element.scrollIntoView({ block: "nearest" });
      const rect = element.getBoundingClientRect();
      return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
    }, selector, fraction));
  };
  const open = async (url) => {
    await cdp.send("Page.navigate", { url });
    await waitFor(`location.href === ${JSON.stringify(url)} && document.readyState === 'complete'`, url);
  };
  const viewBox = () => inPage(() => {
    const { x, y, width, height } = document.querySelector("#global-view-canvas").viewBox.baseVal;
    return [x, y, width, height];
  });
  const title = () => evaluate("document.querySelector('.hero h1').textContent");
  const crumb = () => evaluate("document.querySelector('.crumb.current')?.textContent");
  const lede = () => evaluate("document.querySelector('.hero .lede').textContent");
  const graphCounts = () => evaluate(`[
    document.querySelectorAll('#global-view [data-node-id]').length,
    document.querySelectorAll('#global-view [data-relationship-id]').length,
    document.querySelectorAll('#global-view .global-trunk').length,
  ]`);
  const toggle = "#perspective-button";
  const chooser = "#global-view-chooser";
  const destination = (id) => `${chooser} button[data-view-id="${id}"]`;
  const card = (id) => `#module-grid [data-module-id="${id}"]`;
  const node = (id) => `#global-view [data-node-id="${id}"]`;
  const edge = (id) => `#global-view [data-relationship-id="${id}"]`;
  const qa = "checkpoint-final-qa-evidence";
  const calibration = "v4-t07-calibration-request";
  const release = "release-membership-derivation";
  const persistenceView = "checkpoint-evidence-persistence-internal";
  const handoffView = "checkpoint-to-batch-release";
  const qaRelation = `candidate-collaboration:${qa}-to-${release}`;
  const localQaLabel = `#relationship-label-layer [data-collaboration-id="${qaRelation}"]`;
  const detail = "#relationship-detail";
  const detailId = () => evaluate("document.querySelector('#detail-content').dataset.collaborationId");
  const waitForRelationshipDetail = (id) => waitFor(
    `document.querySelector('${detail}').open && document.querySelector('#detail-content').dataset.collaborationId === ${JSON.stringify(id)}`,
    `Evidence for ${id}`,
  );
  const closeEvidence = async () => {
    await pressKey("Escape");
    await waitFor(`!document.querySelector('${detail}').open`, "close Evidence before activating the graph again");
    await waitForPaint();
  };
  const hasD050Entry = () => inPage(() => [...document.querySelectorAll("#detail-content button")]
    .some((button) => button.textContent === "打开：精确证据进入请求"));
  const localRelationship = (id) => `#relationship-label-layer [data-collaboration-id="${id}"]`;
  const clickLocalLabel = async (id) => {
    const selector = localRelationship(id);
    await waitFor(`document.querySelector(${JSON.stringify(selector)})`, `Local label ${id}`);
    await inPage((selector) => document.querySelector(selector).scrollIntoView({ block: "center" }), selector);
    await waitForPaint();
    await click(selector);
    await waitForRelationshipDetail(id);
  };
  const clickLocalWire = async (id) => {
    await inPage((id) => {
      document.querySelector(`g[data-collaboration-id="${id}"] .graph-edge-hit`).scrollIntoView({ block: "center" });
    }, id);
    await waitForPaint();
    const point = await inPage((id) => {
      const hit = document.querySelector(`g[data-collaboration-id="${id}"] .graph-edge-hit`);
      if (!hit) return null;
      const length = hit.getTotalLength();
      for (let step = 2; step < 19; step += 1) {
        const { x, y } = hit.getPointAtLength(length * step / 20).matrixTransform(hit.getScreenCTM());
        if (document.elementFromPoint(x, y) === hit) return { x, y };
      }
      return null;
    }, id);
    assert.ok(point, `Expected a visible clickable wire for ${id}`);
    await clickPoint(point);
    await waitForRelationshipDetail(id);
  };
  const chooseFlow = async (operation = click) => { await operation(toggle); await operation(destination("data-flow")); };
  const chooseCombined = async () => { await click(toggle); await click(destination("combined")); };
  const verifyGlobal = async (perspective) => {
    assert.equal(await evaluate(`document.querySelector('${chooser}').open`), false);
    assert.equal(await evaluate("document.querySelector('#global-view').hidden"), false);
    await inPage((perspective) => {
      const scope = window.ARCHITECTURE_EXPLORER_DATA.view_projection.perspective_index[perspective];
      const ids = (attribute) => Array.from(document.querySelectorAll(`#global-view [${attribute}]`),
        (element) => element.getAttribute(attribute)).sort();
      return { rendered: [ids("data-node-id"), ids("data-relationship-id")],
        expected: [scope.node_ids.slice().sort(), scope.relationship_ids.slice().sort()] };
    }, perspective).then(({ rendered, expected }) => assert.deepEqual(rendered, expected));
  };
  const verifyOverview = async (notice) => {
    assert.equal(await title(), "数据流总览");
    if (notice) assert.match(await lede(), notice);
  };
  const capture = async (name) => {
    const image = await cdp.send("Page.captureScreenshot", { format: "png" });
    fs.writeFileSync(path.join(path.dirname(evidencePath), name), Buffer.from(image.data, "base64"));
  };
  const problems = [];
  const network = [];
  const observations = [];
  await cdp.send("Runtime.enable");
  await cdp.send("Network.enable");
  cdp.on("Runtime.exceptionThrown", (event) => problems.push(event.exceptionDetails.exception?.description || event.exceptionDetails.text));
  cdp.on("Network.requestWillBeSent", ({ request }) => {
    if (/^https?:/.test(request.url)) network.push(request.url);
  });
  await cdp.send("Network.emulateNetworkConditions", {
    offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0,
  });
  for (const width of [1440, 428]) {
    const started = Date.now();
    await cdp.send("Emulation.setDeviceMetricsOverride", { width, height: 900, mobile: false, deviceScaleFactor: 1 });
    await open(pageUrl);
    const bundle = await evaluate("Boolean(document.querySelector('[data-project-id=translate]'))");
    if (bundle) {
      await click('[data-project-id="translate"]');
      await waitFor("location.pathname.endsWith('/translate/index.html') && document.readyState === 'complete'", "translate selector");
    }
    await waitFor("document.querySelector('#perspective-button')?.hidden === false", "translate Perspective available");
    assert.equal(await title(), "顶层架构");
    await click(toggle);
    assert.equal(await inPage((selector) => document.querySelector(selector)?.getAttribute("aria-current"), destination("combined")),
      "true", `The Perspective menu marks combined as current at ${width}px`);
    await clickPoint({ x: 2, y: 2 });
    assert.equal(await focused(toggle), true);
    await focus(card("production-control"));
    await chooseFlow();
    await verifyOverview(/尚未收录/);
    await click("#back-button");
    assert.equal(await focused(card("production-control")), true);

    await click("#global-view-button");
    const combinedCounts = await graphCounts();
    await verifyGlobal("combined");
    const fitted = await viewBox();
    await chooseFlow(activate);
    await verifyGlobal("data-flow");
    const flowFit = await viewBox();
    await pressKey("0", { code: "Digit0" });
    assert.deepEqual(await viewBox(), flowFit);
    await click("#back-button");
    assert.equal(await focused("#global-view-canvas"), true);
    await click(node(qa));
    assert.equal(await evaluate(`document.querySelector('${detail}').open`), true);
    await closeEvidence();
    assert.equal(await focused(node(qa)), true);
    await chooseFlow();
    assert.equal(await evaluate(`document.querySelector('${chooser}').open`), false,
      "Switching from the global map after closing QA detail must not open a location chooser");
    await verifyGlobal("data-flow");
    await click("#back-button");
    assert.equal(await focused(node(qa)), true);
    await activate(node(calibration));
    assert.equal(await hasD050Entry(), true, "Combined node detail offers the D050 Evidence");
    await closeEvidence();
    await activate(node("batch-release-debt-reconciliation"));
    assert.equal(await crumb(), "从封存工件到批次发布");
    await waitFor(`document.querySelector(${JSON.stringify(localQaLabel)})`, "Local QA relationship label");
    await focus(card(qa));
    await focus(localQaLabel);
    const switchPoint = await inPage((selector) => {
      const { x, y, width, height } = document.querySelector(selector).getBoundingClientRect();
      return { x: x + width / 2, y: y + height / 2 };
    }, toggle);
    const activateSwitch = { button: "left", clickCount: 1 };
    await mouse("mousePressed", switchPoint.x, switchPoint.y, activateSwitch);
    await cdp.send("Emulation.setDeviceMetricsOverride", { width, height: 899, mobile: false, deviceScaleFactor: 1 });
    await waitForPaint();
    await mouse("mouseReleased", switchPoint.x, switchPoint.y, activateSwitch);
    await click(destination("data-flow"));
    await cdp.send("Emulation.setDeviceMetricsOverride", { width, height: 900, mobile: false, deviceScaleFactor: 1 });
    await click(destination(handoffView));
    await click("#back-button");
    await waitFor(`document.activeElement.matches(${JSON.stringify(localQaLabel)})`,
      "Return restores the local QA label after the graph redraw");
    await click("#back-button");
    assert.deepEqual(await viewBox(), fitted);
    await mouse("mouseWheel", width / 2, 330, { deltaY: -250, deltaX: 0 });
    await mouse("mousePressed", width / 2, 120, { button: "left", clickCount: 1 });
    await mouse("mouseMoved", width / 2 + 30, 149, { button: "left", buttons: 1 });
    await mouse("mouseReleased", width / 2 + 30, 149, { button: "left", clickCount: 1 });
    const originalViewport = await viewBox();
    assert.notDeepEqual(originalViewport, fitted);
    await focus(node(qa));
    await chooseFlow(activate);
    await verifyGlobal("data-flow");
    assert.deepEqual(await viewBox(), flowFit);
    await pressKey("=", { code: "Equal" });
    const zoomedFlow = await viewBox();
    await pressKey("ArrowLeft");
    const flowViewport = await viewBox();
    assert.notDeepEqual(zoomedFlow, flowFit);
    assert.notDeepEqual(flowViewport, zoomedFlow);
    await activate(node(qa));
    await closeEvidence();
    await chooseCombined();
    await verifyGlobal("combined");
    await click("#back-button");
    assert.deepEqual(await viewBox(), flowViewport);
    assert.equal(await focused(node(qa)), true);
    await click("#back-button");
    assert.deepEqual(await viewBox(), originalViewport);
    assert.equal(await focused(node(qa)), true);

    await activate(node("checkpoint-evidence-persistence"));
    await focus(card(qa));
    await chooseFlow(activate);
    assert.deepEqual(await evaluate(`Array.from(document.querySelectorAll('${chooser} [data-view-id]'), b => b.textContent)`),
      ["Checkpoint 证据工件", "从封存工件到批次发布"]);
    await pressKey("Escape");
    assert.equal(await focused(toggle), true);
    assert.equal(await crumb(), "Checkpoint 证据工件");
    await chooseFlow();
    await click(`${chooser} .dialog-close`);
    assert.equal(await focused(toggle), true);
    await chooseFlow();
    await click(destination(persistenceView));
    assert.equal(await focused(card(qa)), true);
    await pressKey("F10", { modifiers: 8 });
    await activate("#context-detail-toggle");
    assert.equal(await inPage((selector) => document.querySelector(selector).getAttribute("aria-expanded"), card(qa)), "true");
    await inPage(() => window.scrollBy(0, 105));
    const localScroll = await evaluate("scrollY");
    await activate(card(qa));
    assert.equal(await crumb(), "从封存工件到批次发布");
    await activate(card(release));
    assert.equal(await crumb(), "发布成员资格与后继选择");
    await activate(card(release));
    await click(".view-navigation-link");
    assert.equal(await crumb(), "从终结门禁到实际批次发布");
    for (const sender of ["batch-release-debt-reconciliation", release]) {
      const id = `candidate-collaboration:${sender}-to-batch-canonical-close-records`;
      await clickLocalLabel(id);
      assert.match(await evaluate("document.querySelector('#detail-content h2').textContent"), /→ 批次收口与发布记录/);
      assert.match(await evaluate("document.querySelector('#detail-content').textContent"), /advance_full_book_batch013\.py/);
      await closeEvidence();
    }
    await click("#back-button");
    await click("#back-button");
    assert.equal(await focused(card(release)), true);
    await click("#back-button");
    assert.equal(await focused(card(qa)), true);
    assert.equal(await evaluate("scrollY"), localScroll);
    assert.equal(await inPage((selector) => document.querySelector(selector).getAttribute("aria-expanded"), card(qa)), "true");
    await click("#back-button");
    assert.equal(await focused(card(qa)), true);
    await click("#back-button");
    await activate(edge(qaRelation));
    await closeEvidence();
    await chooseFlow();
    await verifyGlobal("data-flow");
    await click("#back-button");
    assert.equal(await focused(edge(qaRelation)), true, "Return restores the global relationship focus");
    await chooseFlow();
    await verifyGlobal("data-flow");
    await click("#home-button");
    await verifyOverview();
    await click("#global-view-button");
    await waitForPaint();
    const flowCounts = await graphCounts();
    await verifyGlobal("data-flow");
    assert.deepEqual(await viewBox(), flowFit);
    assert.equal(await evaluate("document.querySelector('#global-view-canvas').getBoundingClientRect().top"), 0);
    assert.equal(await evaluate("Boolean(document.querySelector('#global-view-coverage'))"), false);
    await click(toggle);
    const coverage = await evaluate("document.querySelector('#perspective-coverage').textContent");
    assert.match(coverage, /原文定位/);
    assert.match(coverage, /分诊/);
    assert.match(coverage, /批次收口/);
    assert.match(coverage, /当次工件/);
    await pressKey("Escape");
    assert.equal(await focused(toggle), true);
    assert.deepEqual(await viewBox(), flowFit);
    await focus("#global-view-canvas");
    const clearance = await inPage(() => {
      const { canvas, bounds } = window.ARCHITECTURE_EXPLORER_GLOBAL_VIEW;
      const start = new DOMPoint(bounds.x, bounds.y).matrixTransform(canvas.getScreenCTM());
      const end = new DOMPoint(bounds.x + bounds.width, bounds.y + bounds.height).matrixTransform(canvas.getScreenCTM());
      return {
        left: start.x - document.querySelector("#back-button").getBoundingClientRect().right,
        right: document.querySelector("#perspective-button").getBoundingClientRect().left - end.x,
        top: start.y - canvas.getBoundingClientRect().top,
        bottom: innerHeight - end.y,
      };
    });
    assert.ok(clearance.left >= 4 && clearance.right >= 4 && clearance.top >= -0.01 && clearance.bottom >= -0.01, JSON.stringify(clearance));
    await capture(`translate-data-${width}.png`);
    await pressKey("=", { code: "Equal" });
    assert.notDeepEqual(await viewBox(), flowFit);
    await pressKey("0", { code: "Digit0" });
    assert.deepEqual(await viewBox(), flowFit);
    const assertQa = async () => {
      assert.equal(await evaluate(`document.querySelector('${detail}').open`), true);
      assert.equal(await detailId(), qaRelation);
      assert.match(await evaluate("document.querySelector('#detail-content h2').textContent"), /最终 QA.*→.*发布/);
      assert.match(await evaluate("document.querySelector('#detail-content').textContent"), /release_membership\.py/);
      await closeEvidence();
    };
    await click(`${edge(qaRelation)} .global-wire`, 0.25);
    await assertQa();
    await click(`${edge(qaRelation)} .global-label-hit`);
    await assertQa();
    await activate(`${edge(qaRelation)}`);
    await assertQa();
    await activate(`#global-view .global-trunk[data-target-node-id="${release}"]`);
    assert.equal(await evaluate("document.querySelectorAll('#global-trunk-chooser li').length"), 2);
    await activate("#global-trunk-chooser li:first-child button");
    await assertQa();
    await activate(node(calibration));
    assert.equal(await evaluate(`document.querySelector('${detail}').open`), true);
    assert.equal(await hasD050Entry(), true, "The data-flow scope includes the exact D050 handoff Evidence");
    await closeEvidence();
    await click("#home-button");
    await verifyOverview();
    await click("#global-view-button");
    await chooseFlow();
    await verifyGlobal("data-flow");
    await chooseCombined();
    await verifyGlobal("combined");
    await chooseFlow();
    await click("#home-button");
    const navigate = width === 1440 ? click : activate;
    await click(card("v4-t07-frozen-checkpoint-slice"));
    assert.equal(await crumb(), "冻结顺序如何约束请求？");
    const frozenToRequest = "candidate-collaboration:v4-t07-frozen-order-to-request";
    await clickLocalLabel(frozenToRequest);
    assert.equal(await detailId(), frozenToRequest);
    assert.match(await evaluate("document.querySelector('#detail-content').textContent"), /FROZEN_SOURCE_UNITS_MISSING/);
    await closeEvidence();
    await navigate(card(calibration));
    assert.equal(await crumb(), "请求字段与脚注依据来自哪里？");
    await click("#home-button");
    await click(card("document-translation-view"));
    assert.equal(await crumb(), "IR 地址如何成为翻译视图？");
    await navigate(card("v4-t07-translation-segments"));
    assert.equal(await crumb(), "翻译视图如何进入范围与请求？");
    await navigate(card(calibration));
    assert.equal(await crumb(), "请求字段与脚注依据来自哪里？");
    await navigate(card("v4-t07-d050-exact-binding"));
    assert.equal(await crumb(), "D050 证据如何绑定到这张请求？");
    await clickLocalLabel("candidate-collaboration:v4-t07-d050-exact-binding-to-request");
    assert.match(await evaluate("document.querySelector('#detail-content').textContent"), /selection\.py/);
    await closeEvidence();
    await click("#back-button");
    await navigate(card(calibration));
    assert.equal(await crumb(), "组装好的请求由谁接手？");
    const requestToRoute = "candidate-collaboration:v6-t6-effective-request-to-routing";
    await clickLocalLabel(requestToRoute);
    assert.equal(await detailId(), requestToRoute);
    assert.match(await evaluate("document.querySelector('#detail-content h2').textContent"), /生效请求.*→.*语义路由/);
    const routeReview = await evaluate("document.querySelector('#detail-content').textContent");
    if (trusted) {
      assert.match(routeReview, /APPROVED · 需要复核/);
      assert.match(routeReview, /批准范围：5 条 Evidence · github-comment:/);
    } else {
      assert.match(routeReview, /批准范围：无/);
    }
    assert.match(await evaluate("document.querySelector('#detail-content').textContent"), /production_checkpoint\.py/);
    await closeEvidence();
    await clickLocalWire(requestToRoute);
    assert.equal(await detailId(), requestToRoute);
    await closeEvidence();
    await navigate(card("translation-routing-and-acquisition"));
    assert.equal(await crumb(), "语义路由与候选获取");
    await click("#back-button");
    const assembly = "candidate-collaboration:v6-t6-assembly-to-effective-request";
    const rawToQa = "candidate-collaboration:v6-t6-request-bound-raw-to-qa";
    await waitFor(`document.querySelector(${JSON.stringify(localRelationship(assembly))})`, "Previous view relationship is drawn");
    await inPage((gesture, previousId, nextId) => {
      window.addEventListener(gesture, () => {
        // Observe the new View before the browser can run a deferred geometry refresh.
        const previous = `[data-collaboration-id="${previousId}"]`;
        const next = `[data-collaboration-id="${nextId}"]`;
        window.rawViewGraphAtHandoff = {
          previous: Boolean(document.querySelector(`#relationship-label-layer ${previous}, #relationship-edge-layer ${previous}`)),
          line: Boolean(document.querySelector(`#relationship-edge-layer ${next} .graph-edge`)),
          hit: Boolean(document.querySelector(`#relationship-edge-layer ${next} .graph-edge-hit`)),
          label: Boolean(document.querySelector(`#relationship-label-layer ${next}`)),
        };
      }, { once: true });
    }, width === 1440 ? "click" : "keydown", assembly, rawToQa);
    await navigate(card("v6-t6-request-bound-raw"));
    assert.equal(await crumb(), "哪些 RAW 可以交给当前 QA？");
    assert.deepEqual(await evaluate("window.rawViewGraphAtHandoff"),
      { previous: false, line: true, hit: true, label: true },
      "The RAW View must replace the previous relationship with its own line, hit target and label");
    await navigate(card("v6-t6-request-bound-raw"));
    assert.match(await evaluate("document.querySelector('#detail-content').textContent"), /何时复用 RAW，何时重新获取/);
    await closeEvidence();
    await clickLocalLabel(rawToQa);
    assert.match(await evaluate("document.querySelector('#detail-content h2').textContent"), /生效请求匹配的 RAW.*→.*QA/);
    await closeEvidence();
    await capture(`translate-request-raw-${width}.png`);
    await navigate(card("quality-qa-record"));
    assert.equal(await crumb(), "候选结果处置");
    await clickLocalLabel("candidate-collaboration:translation-routing-and-acquisition-to-quality-qa-record");
    assert.match(await evaluate("document.querySelector('#detail-content').textContent"), /提交 RAW/);
    await closeEvidence();
    await navigate(card("quality-human-required-triage"));
    assert.equal(await crumb(), "审核材料、复处理与人工裁决");
    await clickLocalLabel("candidate-collaboration:quality-reprocessing-record-to-quality-human-required-triage");
    assert.match(await evaluate("document.querySelector('#detail-content').textContent"), /未传升级理由/);
    await closeEvidence();
    await navigate(card("quality-human-required-triage"));
    const reading = await evaluate("document.querySelector('#detail-content').textContent");
    assert.match(reading, /空的上下文要求/);
    assert.match(reading, /直接传入 TRUE_SEMANTIC_HUMAN/);
    assert.match(reading, /当前讲解批准范围：无/);
    await closeEvidence();
    await click("#back-button");
    await click("#back-button");
    assert.equal(await focused(card("quality-qa-record")), true);
    await click("#back-button");
    assert.equal(await focused(card("v6-t6-request-bound-raw")), true);
    observations.push({ project: "translate", width, combinedCounts, flowCounts, clearance, originalViewport, flowFit, localScroll, elapsedMs: Date.now() - started });

    if (!bundle) continue;
    await click("#project-selector-button");
    await waitFor(`location.href === ${JSON.stringify(pageUrl)}`, "return to project selector");
    await click('[data-project-id="itsdangerous"]');
    await waitFor("location.pathname.endsWith('/itsdangerous/index.html') && document.readyState === 'complete'", "ItsDangerous selector");
    await waitFor("document.querySelector('#perspective-button')?.hidden === false", "ItsDangerous Perspective available");
    await click("#global-view-button");
    await click(node("hmac-algorithm"));
    await closeEvidence();
    await chooseFlow(activate);
    await verifyGlobal("data-flow");
    assert.match(await evaluate("document.querySelector('#global-view-canvas').getAttribute('aria-label')"), /数据流视角/);
    await chooseCombined();
    await verifyGlobal("combined");
    assert.equal(await evaluate("document.querySelector('#global-view-canvas').getAttribute('aria-label')"), "当前项目的全局架构图");
    await activate(node("signer"));
    await focus(card("hmac-algorithm"));
    await chooseFlow(activate);
    assert.equal(await focused(card("hmac-algorithm")), true, "Only one matching location, focused directly");
    await click("#home-button");
    await verifyOverview();
    await click("#global-view-button");
    assert.deepEqual(await graphCounts(), [3, 2, 0]);
    await capture(`itsdangerous-data-${width}.png`);
    await click(`${edge("signer-delegates-to-hmac")} .global-label-hit`);
    assert.equal(await detailId(), "signer-delegates-to-hmac");
    assert.match(await evaluate("document.querySelector('#detail-content').textContent"), /src\/itsdangerous\/signer.py/);
    observations.push({ project: "itsdangerous", width, flowCounts: [3, 2, 0] });
  }
  assert.deepEqual(problems, []);
  assert.deepEqual(network, []);
  fs.writeFileSync(evidencePath, JSON.stringify({ observations, problems, network }, null, 2));
}

module.exports = { verifyPerspectives };
