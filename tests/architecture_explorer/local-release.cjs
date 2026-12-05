"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");

function reviewRoute(relationId) {
  const { root_view_id, view_index } = window.ARCHITECTURE_EXPLORER_DATA.view_projection;
  const queue = [[root_view_id, []]];
  const seen = new Set();
  for (const [view, route] of queue) {
    if (seen.has(view)) continue;
    seen.add(view);
    const record = view_index[view];
    if (record.relationship_ids.includes(relationId)) return route;
    for (const {node_id, primary_action: action} of record.appearances) {
      if (action?.kind === "open-view" && node_id !== record.scope_node_id) {
        queue.push([action.target_view_id, [...route, node_id]]);
      }
    }
  }
  throw new Error("The reviewed Relationship has no public route");
}

function readPage(nodeId, relationId) {
  const { local_release, view_projection } = window.ARCHITECTURE_EXPLORER_DATA;
  const node = view_projection.node_index[nodeId];
  const relation = view_projection.relationship_index[relationId];
  const nodeEvidence = node.review_detail.decision.claims.find(claim => claim.kind === "CANDIDATE_EVIDENCE").value.map(item => item.evidence_id);
  const relationshipEvidence = relation.review.approved_scope[0].evidence_ids;
  return {
    url: location.href,
    release: local_release,
    nodeEvidence, relationshipEvidence,
    evidencePresent: [...nodeEvidence, ...relationshipEvidence].every(id => view_projection.evidence_index[id]),
    offlineResources: performance.getEntriesByType("resource").every(item => new URL(item.name).protocol === "file:")
  };
}

async function verifyLocalRelease({ cdp, evaluate, waitFor, waitForPaint, evidencePath, pageUrl }) {
  const nodeId = "quality-human-escalation-reason";
  const relationId = "candidate-collaboration:quality-human-escalation-reason-to-quality-human-required-triage";
  const observations = [];
  const entries = [pageUrl, new URL("../bundle/index.html", pageUrl).href];
  const remote = [];
  await cdp.send("Network.enable");
  cdp.on("Network.requestWillBeSent", ({ request }) => {
    if (/^https?:/.test(request.url)) remote.push(request.url);
  });
  await cdp.send("Network.emulateNetworkConditions", {
    offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0,
  });

  const click = async (selector) => {
    await waitFor("Boolean(document.querySelector(" + JSON.stringify(selector) + "))", "Missing " + selector);
    await evaluate("document.querySelector(" + JSON.stringify(selector) + ").click()");
    await waitForPaint();
  };
  const facts = () => evaluate("Object.fromEntries([...document.querySelectorAll('#detail-content dt')].map(term => [term.textContent, term.nextElementSibling.textContent]))");

  for (const entry of entries) {
    await cdp.send("Page.navigate", { url: entry });
    if (entry !== pageUrl) await click('[data-project-id="translate"]');
    await waitFor("Boolean(window.ARCHITECTURE_EXPLORER_DATA?.local_release)", "Missing Translate release payload");
    await waitForPaint();
    const route = await evaluate("(" + reviewRoute + ")(" + JSON.stringify(relationId) + ")");
    for (const node of route) await click('[data-module-id="' + node + '"]');

    await click('.graph-edge-label[data-collaboration-id="' + relationId + '"]');
    const relationship = await facts();
    assert.equal(relationship["可信来源"], "本地人工确认");
    assert.equal(relationship["批准范围"], "完整 Packet");
    const relationshipText = await evaluate("document.querySelector('#detail-content').textContent");
    assert.match(relationshipText, /已批准 · 当前有效/);
    assert.match(relationshipText, /批准范围：3 条 Evidence/);
    await click(".dialog-close");

    const nodeCard = '[data-module-id="' + nodeId + '"]';
    await evaluate("document.querySelector(" + JSON.stringify(nodeCard) + ").dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 40, clientY: 40}))");
    await click("#context-evidence");
    const node = await facts();
    assert.equal(node["可信来源"], "本地人工确认");
    assert.equal(node["批准范围"], "完整 Packet");
    assert.equal(node["Decision"], "APPROVED");
    assert.equal(node["Node Review State"], "current · exact-match");

    const readback = await evaluate("(" + readPage + ")(" + JSON.stringify(nodeId) + "," + JSON.stringify(relationId) + ")");
    assert.equal(readback.evidencePresent, true);
    assert.equal(readback.offlineResources, true);
    assert.equal(readback.nodeEvidence.length, 2);
    assert.equal(readback.relationshipEvidence.length, 3);
    assert.equal(node["确认记录"], readback.release.confirmation_id);
    assert.equal(relationship["确认记录"], readback.release.confirmation_id);
    observations.push({ entry, route, ...readback, node, relationship });
  }
  const comparable = ({ entry, url, ...result }) => result;
  assert.deepEqual(comparable(observations[0]), comparable(observations[1]));
  assert.deepEqual(remote, []);
  fs.writeFileSync(evidencePath, JSON.stringify({ offline: true, observations }, null, 2));
  console.log("Two fixed offline entries display the same locally approved Node and Relationship");
}

module.exports = { verifyLocalRelease };
