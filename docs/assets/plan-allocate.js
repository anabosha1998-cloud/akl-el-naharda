/* Allocate a dish to every planner slot in one pass.
 *
 * Filling slot by slot is not enough: a dish tagged both فطار and عشاء can be taken by an early
 * breakfast slot and leave a later dinner slot with nothing, even when a complete assignment
 * exists. This finds the largest assignment (Kuhn's augmenting paths), so a slot only stays empty
 * when no complete assignment exists at all.
 *
 * allocate(slots, pools, used)
 *   slots  [{meal}]            one entry per empty slot, in display order
 *   pools  {meal: [title]}     dishes allowed for that meal
 *   used   {title: 1}          dishes already in the plan, never picked
 * returns [title|null] aligned with slots
 */
(function (root) {
  function allocate(slots, pools, used) {
    used = used || {};
    var adj = slots.map(function (s) {
      var list = (pools[s.meal] || []).filter(function (n) { return n && !used[n]; });
      var seen = {}, uniq = [];
      for (var i = 0; i < list.length; i++) {
        if (!seen[list[i]]) { seen[list[i]] = 1; uniq.push(list[i]); }
      }
      return uniq;
    });
    var dishToSlot = {};
    function augment(slot, visited) {
      var cand = adj[slot];
      for (var i = 0; i < cand.length; i++) {
        var d = cand[i];
        if (visited[d]) continue;
        visited[d] = 1;
        if (dishToSlot[d] === undefined || augment(dishToSlot[d], visited)) {
          dishToSlot[d] = slot;
          return true;
        }
      }
      return false;
    }
    for (var s = 0; s < adj.length; s++) augment(s, {});
    var out = [];
    for (var i = 0; i < slots.length; i++) out.push(null);
    for (var d in dishToSlot) {
      if (Object.prototype.hasOwnProperty.call(dishToSlot, d)) out[dishToSlot[d]] = d;
    }
    return out;
  }
  if (typeof module !== "undefined" && module.exports) module.exports = allocate;
  root.PlanAllocate = allocate;
})(typeof window !== "undefined" ? window : globalThis);
