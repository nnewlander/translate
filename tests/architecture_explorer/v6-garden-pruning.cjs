"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");

async function verifyGardenPruning({ cdp, evaluate, waitFor, waitForPaint, pressKey, evidencePath, pageUrl }) {
  const inPage = (fn, ...args) => evaluate(`(${fn})(...${JSON.stringify(args)})`);
  const qa = "checkpoint-final-qa-evidence";
  const debt = "batch-release-debt-reconciliation";
  const target = "release-membership-derivation";
  const evidenceIds = {
    [qa]: "evidence:sha256:b4c7cdb759f69e3c814f698330aed0720c094af57d871b55c0a3c56714b760b0",
    [debt]: "evidence:sha256:8f9f3b8a1b4cb636da36e8a23a92b8b14214efdf79eca9c343085bfc4dc93240",
  };
  const relationship = (source) => `candidate-collaboration:${source}-to-${target}`;
  const edge = (source) => `#global-view [data-relationship-id="${relationship(source)}"]`;
  const node = (id) => `#global-view [data-node-id="${id}"]`;
  const trunk = `.global-trunk[data-target-node-id="${target}"]`;
  const detail = "#relationship-detail";
  const chooser = "#global-trunk-chooser";
  const options = `${chooser} li button`;
  const activate = async (selector) => {
    await inPage((selector) => document.querySelector(selector).focus(), selector);
    await pressKey("Enter");
  };
  const click = async ({ x, y }) => {
    for (const type of ["mousePressed", "mouseReleased"]) {
      await cdp.send("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1 });
    }
  };
  const center = (selector) => inPage((selector) => {
    const { x, y, width, height } = document.querySelector(selector).getBoundingClientRect();
    return { x: x + width / 2, y: y + height / 2 };
  }, selector);
  const gardenPoint = ([x, y]) => inPage((x, y) => new DOMPoint(x, y).matrixTransform(
    document.querySelector("#global-view-canvas").getScreenCTM(),
  ).toJSON(), x, y);
  const choose = async (id) => {
    await activate("#perspective-button");
    await activate(`#global-view-destinations [data-view-id="${id}"]`);
    await waitForPaint();
    assert.equal(await evaluate("document.querySelector('#global-view').hidden"), false);
  };
  const close = async (selector) => {
    await pressKey("Escape");
    await waitFor(`!document.querySelector('${selector}').open`, `Close ${selector}`);
    await waitForPaint();
  };
  const checkEvidence = async (source) => {
    const result = await inPage((detail, evidenceId) => {
      const content = document.querySelector("#detail-content");
      return {
        open: document.querySelector(detail).open,
        id: content.dataset.collaborationId,
        direction: content.querySelector("#detail-title")?.textContent,
        status: content.querySelector(".eyebrow")?.textContent,
        hasEvidence: content.textContent.includes(evidenceId),
      };
    }, detail, evidenceIds[source]);
    assert.equal(result.open, true, `Open Evidence for ${source}`);
    assert.equal(result.id, relationship(source));
    const direction = await inPage((source, target) => [source, target]
      .map((selector) => document.querySelector(selector).getAttribute("aria-label")).join(" → "), node(source), node(target));
    assert.equal(result.direction, direction);
    assert.match(result.status, /待审核|未审核|待审/);
    assert.equal(result.hasEvidence, true);
    await close(detail);
  };
  const assertAbsent = async (selector) => assert.equal(
    await inPage((selector) => Boolean(document.querySelector(selector)), selector), false, selector,
  );
  const openMenu = async () => {
    await activate(trunk);
    assert.equal(await inPage((selector) => document.querySelector(selector).open, chooser), true);
    const directions = await inPage((options) => [...document.querySelectorAll(options)]
      .map((option) => option.querySelector(".global-trunk-direction").textContent), options);
    const expected = await inPage((sources, target) => sources.map((source) =>
      [source, target].map((selector) => document.querySelector(selector).getAttribute("aria-label")).join(" → ")),
    [node(qa), node(debt)], node(target));
    assert.deepEqual(directions, expected);
  };

  const observations = [];
  const errors = [];
  const requests = [];
  await cdp.send("Runtime.enable");
  await cdp.send("Network.enable");
  cdp.on("Runtime.exceptionThrown", ({ exceptionDetails }) => errors.push(exceptionDetails.text));
  cdp.on("Network.requestWillBeSent", ({ request }) => {
    if (/^https?:/.test(request.url)) requests.push(request.url);
  });
  await cdp.send("Network.emulateNetworkConditions", {
    offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0,
  });
  for (const width of [1440, 428]) {
    await cdp.send("Emulation.setDeviceMetricsOverride", { width, height: 900, mobile: false, deviceScaleFactor: 1 });
    await cdp.send("Page.navigate", { url: pageUrl });
    await waitFor(`location.href === ${JSON.stringify(pageUrl)} && document.readyState === 'complete'`, "Fixture entry");
    const project = '[data-project-id="translate"]';
    if (await inPage((selector) => Boolean(document.querySelector(selector)), project)) {
      await click(await center(project));
    }
    await waitFor("document.querySelector('#perspective-button')?.hidden === false", "Perspective control");
    await activate("#global-view-button");

    await choose("data-flow");
    const labelCenter = await center(`${edge(debt)} .global-relation-label`);
    const oldLabel = await inPage(({ x, y }) => {
      const canvas = document.querySelector("#global-view-canvas");
      const point = new DOMPoint(x, y).matrixTransform(canvas.getScreenCTM().inverse());
      return [point.x, point.y];
    }, labelCenter);
    const oldDebtPoints = [[4188, 932.5], oldLabel];
    for (const point of oldDebtPoints) {
      await click(await gardenPoint(point));
      await checkEvidence(debt);
    }

    await choose("test-single");
    for (const id of [qa, debt, target]) {
      assert.equal(await inPage((selector) => Boolean(document.querySelector(selector)), node(id)), true);
    }
    await assertAbsent(trunk);
    await assertAbsent(edge(debt));
    await click(await gardenPoint([4216, 840]));
    await checkEvidence(qa);
    const wire = `${edge(qa)} .global-wire`;
    const arrow = await inPage((wire) => {
      const line = document.querySelector(wire);
      const end = line.getPointAtLength(line.getTotalLength());
      return [line.getAttribute("marker-end"), end.x, end.y];
    }, wire);
    assert.deepEqual(arrow, ["url(#global-arrow-collaboration)", 4262, 840]);
    const branch = await gardenPoint([3831.655, 661.6]);
    await cdp.send("Input.dispatchMouseEvent", { type: "mouseMoved", x: branch.x, y: branch.y });
    const highlight = await inPage((selector) => getComputedStyle(document.querySelector(selector)).strokeWidth, wire);
    assert.equal(highlight, "4.5px");
    await click(branch);
    await checkEvidence(qa);
    const label = `${edge(qa)} .global-relation-label`;
    assert.ok(parseFloat(await inPage((selector) => getComputedStyle(document.querySelector(selector)).fontSize, label)) >= 17);
    await click(await center(label));
    await checkEvidence(qa);

    await inPage((selector) => document.querySelector(selector).focus(), "#global-view-canvas");
    const visited = [];
    for (let tab = 0; tab < 45; tab += 1) {
      await pressKey("Tab");
      const focusId = await evaluate("document.activeElement?.dataset.relationshipId");
      if (focusId) visited.push(focusId);
      if (focusId === relationship(qa)) {
        await pressKey("Enter");
        await checkEvidence(qa);
      }
    }
    assert.ok(visited.includes(relationship(qa)), "QA wire can be reached by Tab");
    assert.ok(!visited.includes(relationship(debt)), "Debt wire is excluded from Tab");
    for (const point of oldDebtPoints) {
      await click(await gardenPoint(point));
      assert.equal(await inPage((selector) => document.querySelector(selector).open, chooser), false);
      const opened = await inPage((detail) => document.querySelector(detail).open
        ? document.querySelector("#detail-content").dataset.collaborationId : null, detail);
      assert.notEqual(opened, relationship(debt));
      if (opened) await close(detail);
    }
    await choose("test-single-detail");
    await activate(node(target));
    const links = await evaluate("[...document.querySelectorAll('#detail-content .module-evidence-links button')].map(button => button.textContent)");
    assert.ok(links.includes("打开：最终 QA 工件提供发布成员依据"));
    assert.ok(!links.includes("打开：批次门禁证据补充发布成员派生"));
    await inPage(() => [...document.querySelectorAll("#detail-content .module-evidence-links button")]
      .find((button) => button.textContent === "打开：最终 QA 工件提供发布成员依据").focus());
    await pressKey("Enter");
    await checkEvidence(qa);

    await choose("test-zero");
    await assertAbsent(trunk);
    await assertAbsent(edge(qa));
    await assertAbsent(edge(debt));

    await choose("test-three");
    await activate(trunk);
    assert.equal(await inPage((options) => document.querySelectorAll(options).length, options), 3);
    await close(chooser);

    await choose("data-flow");
    await openMenu();
    await close(chooser);

    await choose("combined");
    for (const [index, source] of [qa, debt].entries()) {
      await openMenu();
      await inPage((selector, index) => document.querySelectorAll(selector)[index].focus(), options, index);
      await pressKey("Enter");
      await checkEvidence(source);
    }
    await choose("test-parallel-trunks");
    const viewport = () => inPage(() => {
      const { x, y, width, height } = document.querySelector("#global-view-canvas").viewBox.baseVal;
      return [x, y, width, height];
    });
    await inPage(() => document.querySelector("#global-view-canvas").focus());
    const fitted = await viewport();
    await pressKey("=", { code: "Equal" });
    await pressKey("ArrowLeft");
    const saved = await viewport();
    assert.notDeepEqual(saved, fitted);
    const groups = [
      {
        path: "M 4190 795 L 4262 795",
        names: ["test-release-trunk-qa", "test-release-trunk-raw"],
        id: "test-release-trunk-qa",
      },
      {
        path: "M 4170 840 L 4262 840",
        names: ["最终 QA 工件提供发布成员依据", "批次门禁证据补充发布成员派生"],
        id: relationship(qa),
      },
    ];
    assert.equal(await inPage((trunk) => document.querySelectorAll(trunk).length, trunk), 2);
    for (const { path, names, id } of groups) {
      const group = `${trunk}:has(.global-wire[d="${path}"])`;
      await inPage((group) => document.querySelector(group).focus(), group);
      await choose("data-flow");
      await activate("#back-button");
      await waitForPaint();
      assert.deepEqual(await viewport(), saved);
      const restored = await inPage(() => document.activeElement?.querySelector(".global-wire")?.getAttribute("d"));
      assert.equal(restored, path, "Cross-Perspective Back restores the originating trunk");
      await pressKey("Enter");
      assert.equal(await inPage((chooser) => document.querySelector(chooser).open, chooser), true);
      const menu = await inPage((options) => [...document.querySelectorAll(options)]
        .map((option) => option.firstElementChild.textContent), options);
      assert.deepEqual(menu, names);
      await activate(`${chooser} li:first-child button`);
      assert.equal(await inPage((detail) => document.querySelector(detail).open, detail), true);
      const evidence = await inPage((evidenceId) => {
        const content = document.querySelector("#detail-content");
        return [content.dataset.collaborationId, content.textContent.includes(evidenceId)];
      }, evidenceIds[qa]);
      assert.deepEqual(evidence, [id, true]);
      await close(detail);
    }
    observations.push({
      width, single: true, zero: true, three_to_two: true, restored: true, same_target_focus: true,
      tab_targets: [...new Set(visited)], node_detail_links: links,
    });
  }
  assert.deepEqual(errors, []);
  assert.deepEqual(requests, []);
  const browser = await cdp.send("Browser.getVersion");
  fs.writeFileSync(evidencePath, JSON.stringify({ browser, observations, errors, requests }, null, 2));
}

module.exports = { verifyGardenPruning };
