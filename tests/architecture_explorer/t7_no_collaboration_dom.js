(async () => {
  "use strict";

  const assert = (condition, message) => { if (!condition) throw new Error(message); };
  const nextPaint = () => new Promise((resolve) => window.setTimeout(resolve, 80));

  try {
    document.querySelector('[data-module-id="document-understanding"]').click();
    await nextPaint();
    assert(document.querySelectorAll("#module-grid .module-card").length === 2, "candidate nodes disappeared with the collaboration record");
    const graph = document.querySelector("#relationship-graph");
    assert(graph.hasAttribute("hidden"), "the empty relationship SVG lacks its hidden attribute");
    assert(getComputedStyle(graph).display === "none", "the empty relationship SVG still occupies space");
    assert(document.querySelectorAll(".graph-edge.candidate").length === 0, "an inferred candidate edge was drawn without a collaboration record");
    assert(document.querySelectorAll(".graph-edge-label.candidate").length === 0, "an inferred candidate label was drawn without a collaboration record");
    assert(document.querySelector("#candidate-collaborations").hidden, "the empty candidate collaboration fallback remains visible");

    document.querySelector('[data-module-id="document-package-extraction"]').click();
    const detail = document.querySelector("#detail-content");
    assert(detail.querySelector(".empty-evidence")?.textContent === "当前页面未列出与此对象直接关联的正式关系。", "empty notice must be limited to formal relationships shown on this page");

    document.documentElement.dataset.t7NoCollaboration = "pass";
  } catch (error) {
    document.documentElement.dataset.t7NoCollaboration = "fail";
    document.documentElement.dataset.t7NoCollaborationError = String(error?.message || error);
  }
})();
