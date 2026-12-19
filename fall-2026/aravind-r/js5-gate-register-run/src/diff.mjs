// diff (plan.json step 7): per board, today's listing ids against the ids memory lists as live.
// A board whose listing failed is excluded: none of its remembered ids is removed or kept
// (review #3, fix 4e). Returns the diff and the context E_diff needs to recompute it.
import { liveIds } from './memory.mjs';

export function computeDiff(listings, memory) {
  const boards = {};
  const excluded = [];
  const edgeBoards = [];
  for (const l of listings) {
    const remembered = liveIds(memory, l.board);
    edgeBoards.push({ board: l.board, listing_ok: l.ok === true, listingIds: l.ids, memoryLiveIds: remembered });
    if (l.ok !== true) { excluded.push(l.board); continue; }
    const L = new Set(l.ids);
    const M = new Set(remembered);
    boards[l.board] = { added: l.ids.filter(x => !M.has(x)), removed: remembered.filter(x => !L.has(x)), kept: l.ids.filter(x => M.has(x)) };
  }
  return { diff: { boards, excluded }, edgeCtx: { boards: edgeBoards } };
}
