(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.ARCHITECTURE_EXPLORER_STATE = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const initialState = (rootViewId, perspectiveId) => {
    const state = {
      levelId: "top-level",
      navigationPath: [{ viewId: "top-level", originNodeId: null }],
      parentModuleId: null,
      detailModuleId: null,
      relationshipId: null,
      contextMenu: null,
      expandedNodeIds: [],
      focusNodeId: null,
    };
    if (rootViewId) {
      state.levelId = rootViewId;
      state.navigationPath[0].viewId = rootViewId;
    }
    if (perspectiveId) state.navigationPath[0].perspectiveId = perspectiveId;
    return state;
  };

  const navigationState = (state, navigationPath) => {
    const levelId = navigationPath.findLast((frame) => frame.kind !== "global").viewId;
    return {
      ...state,
      levelId,
      navigationPath,
      parentModuleId: levelId === navigationPath[0].viewId ? null : levelId,
      detailModuleId: null,
      relationshipId: null,
      contextMenu: null,
      expandedNodeIds: [],
      focusNodeId: null,
    };
  };

  const appearancePrimaryAction = (state, primaryAction, isScopeNode) => {
    const perspectiveId = state.navigationPath.at(-1).perspectiveId;
    if (isScopeNode || (
      primaryAction?.kind === "open-view"
      && state.navigationPath.some((frame) => frame.perspectiveId === perspectiveId
        && frame.viewId === primaryAction.target_view_id)
    )) return null;
    return primaryAction;
  };

  const returnToFrame = (state, index) => {
    const departed = state.navigationPath[index + 1];
    return {
      ...navigationState(state, state.navigationPath.slice(0, index + 1)),
      expandedNodeIds: departed.originExpandedNodeIds || [],
      focusNodeId: departed.originNodeId,
    };
  };

  const enterView = (state, targetViewId, originNodeId) => {
    const perspectiveId = state.navigationPath.at(-1).perspectiveId;
    return navigationState(state, [...state.navigationPath, {
      viewId: targetViewId, originNodeId,
      ...(perspectiveId ? { perspectiveId } : {}),
      ...(state.expandedNodeIds.length ? { originExpandedNodeIds: state.expandedNodeIds } : {}),
    }]);
  };

  const reduce = (state, action) => {
    if (action.type === "GLOBAL_OPEN" && state.navigationPath.at(-1).kind !== "global") {
      const perspectiveId = state.navigationPath.at(-1).perspectiveId;
      return navigationState(state, [
        ...state.navigationPath,
        {
          kind: "global", originNodeId: null, originExpandedNodeIds: state.expandedNodeIds,
          ...(perspectiveId ? { perspectiveId } : {}),
        },
      ]);
    }
    if (action.type === "PERSPECTIVE_ENTER") {
      return {
        ...navigationState(state, [...state.navigationPath, {
          perspectiveId: action.perspectiveId, viewId: action.targetViewId,
          originNodeId: action.originNodeId, originExpandedNodeIds: state.expandedNodeIds,
          notice: action.notice,
        }]),
        focusNodeId: action.nodeId,
      };
    }
    if (action.type === "GLOBAL_ENTER_VIEW" && state.navigationPath.at(-1).kind === "global") {
      return enterView(state, action.targetViewId, action.nodeId);
    }
    if (action.type === "NODE_DETAIL_TOGGLE") {
      const expanded = state.expandedNodeIds.includes(action.moduleId)
        ? state.expandedNodeIds.filter((moduleId) => moduleId !== action.moduleId)
        : [...state.expandedNodeIds, action.moduleId];
      return { ...state, contextMenu: null, expandedNodeIds: expanded };
    }
    if (action.type === "CONTEXT_OPEN") {
      return { ...state, contextMenu: { moduleId: action.moduleId, x: action.x, y: action.y } };
    }
    if (action.type === "ESCAPE" || action.type === "OUTSIDE_POINTER") {
      if (!state.contextMenu) return state;
      return { ...state, contextMenu: null };
    }
    if (action.type === "APPEARANCE_PRIMARY") {
      if (state.contextMenu) return { ...state, contextMenu: null };
      const primaryAction = appearancePrimaryAction(state, action.primaryAction, action.isScopeNode);
      if (primaryAction?.kind === "open-view") {
        return enterView(state, primaryAction.target_view_id, action.nodeId);
      }
      return { ...state, detailModuleId: action.nodeId, relationshipId: null };
    }
    if (action.type === "APPEARANCE_EXPLICIT_VIEW") {
      if (action.targetViewId === state.levelId) return state;
      const perspectiveId = state.navigationPath.at(-1).perspectiveId;
      const index = state.navigationPath.findLastIndex((frame) => frame.perspectiveId === perspectiveId
        && frame.viewId === action.targetViewId);
      return index < 0
        ? enterView(state, action.targetViewId, action.nodeId)
        : returnToFrame(state, index);
    }
    if (action.type === "BACK") {
      if (state.navigationPath.length <= 1) return navigationState(state, state.navigationPath.slice(0, 1));
      return returnToFrame(state, state.navigationPath.length - 2);
    }
    if (action.type === "HOME") {
      const path = action.targetViewId ? [{
        viewId: action.targetViewId, perspectiveId: state.navigationPath.at(-1).perspectiveId,
        originNodeId: null,
      }] : state.navigationPath.slice(0, 1);
      return navigationState(state, path);
    }
    if (action.type === "FOCUS_RESTORED") return { ...state, focusNodeId: null };
    if (action.type === "MENU_EVIDENCE") {
      return { ...state, contextMenu: null, relationshipId: action.relationshipId || null };
    }
    if (action.type === "RELATIONSHIP_PRIMARY") {
      return { ...state, contextMenu: null, relationshipId: action.relationshipId };
    }
    if (action.type === "DETAIL_CLOSED") {
      return { ...state, detailModuleId: null, relationshipId: null };
    }
    return state;
  };

  const nextSnapshotOpen = (open, { isMouseActivation, hasSelectedText }) => {
    if (isMouseActivation && hasSelectedText) return open;
    return !open;
  };

  return { appearancePrimaryAction, initialState, nextSnapshotOpen, reduce };
});
