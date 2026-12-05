---
contract_family: architecture-explorer-acceptance
contract_version: 5
contract_ref: architecture-explorer/v5
status: current
effective_baseline: 95b819194755a8985069eec3c99d4b8bf2628d0e
runtime_authority: false
authority_issue: https://github.com/nnewlander/translate/issues/123
implementation_issue: https://github.com/nnewlander/translate/issues/126
fixed_starting_baseline: b9fe2a82460026ff242b564400003fa2c13c071a
proposed_spec_sha256: a00091e80ca5ffb28c48533e30df121380300fb3cf9a4af30976aed5e0a6b0b3
inherits: architecture-explorer/v4
activation: candidate-head-acceptance-then-contract-status-only-switch
content_delta_manifest_schema: architecture-explorer.content-delta-manifest.v1
---

# Architecture Explorer v5 current acceptance contract

## Contract status

- current_contract: architecture-explorer/v5
- target_contract: architecture-explorer/v5
- target_status: current
- effective_baseline: 95b819194755a8985069eec3c99d4b8bf2628d0e

## Inheritance and Delta

P0 was developed from `03189be2e24f4fdc00ad7485ccb1636ee74774f7`.
The v5 Manifest v1 compares the candidate Head with the fixed P0 combination
`b9fe2a82460026ff242b564400003fa2c13c071a`. The Manifest records the exact
Git-backed object delta, including an empty delta when the architecture
inventory is identical.

The candidate replaces the Owner workflow evidence in v4 gate 2 with the
single Codex submission and automatic local release specified in
[#123](https://github.com/nnewlander/translate/issues/123) and exercised in
[#126](https://github.com/nnewlander/translate/issues/126). It inherits the
remaining v4 gates and preserves the original historical bindings. The Spec
digest is SHA-256 of the #123 issue body in UTF-8 with LF and one final LF.

## Acceptance gates

1. **Content breadth and depth.** Provide the seven-module audit and findings
   for the five priority areas. Compare Nodes, Relationships by semantics and
   review coverage, Views, Appearances, Evidence, Perspectives and actual
   navigation paths from Git-backed authoritative inputs. Identify material
   increases and remaining coverage limits.
2. **Trusted review and Owner effort.** Retain the evidence from the real
   mixed Node, Collaboration and Decomposition review and its original
   approval scope. Verify the single-submission path with a real translate
   batch that contains a Node and a Relationship. The Owner makes one
   explicit submission in Codex
   that records the decisions and authorizes import and publication. Record
   one submission and zero extra confirmations, required GitHub comments,
   per-batch Anchor registrations or installations, and separate import
   authorizations. The local path verifies the exact Packet, scope, Evidence,
   source snapshot and targets, then atomically imports the batch, updates
   State, builds both entries, switches their common active version and reads
   back the same decisions, scope and Evidence from both fixed offline entries.
   Verify interruption recovery and safe retry with the same confirmation.
   Exercise rejection, explicit deferral and omitted Pending objects in
   isolation when these are absent from the real batch. Keep independently
   verifiable historical Decisions, Receipts, Anchors, source bindings,
   Evidence and approved scopes. Identify local human confirmations and
   independently verified historical reviews separately, and expose missing
   historical trust material in audit. Verify project isolation, including an
   identical object ID in another project, and preserve Continuity.
3. **Architecture interfaces and compatibility.** Verify independent
   Relationship semantics and trust, storage-independent View Projection,
   the shared renderer, historical assets, formal Relationship and Evidence,
   recursive navigation without a fixed depth limit, Source Trail and
   offline read-only operation.
4. **Semantic, visual and integration acceptance.** Retain the semantic and
   manual desktop and narrow-screen acceptance for every new View. Assess
   Claims, Evidence, Continuity and scope on their actual source revisions.
   Preserve separate evidence for Windows/Chrome CI and real host trust.
   Require complete Explorer validation, the candidate contract and Manifest
   checks, independent Standards and Spec review, CI and Owner acceptance
   before authorizing later contract activation.
