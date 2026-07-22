/**
 * Whether a config field should be shown, given the current config values.
 * A field may carry a `show_if` rule referencing another field's value:
 *   { field, equals }  |  { field, not }  |  { field, in: [...] }
 * Shared by the config panel (which fields to render) and the node card
 * (which config values to display), so a hidden field never leaks either place.
 */
export function fieldVisible(field, config) {
  const cond = field?.show_if;
  if (!cond) return true;
  const cur = config?.[cond.field];
  if ("equals" in cond) return cur === cond.equals;
  if ("not" in cond) return cur !== cond.not;
  if ("in" in cond) return Array.isArray(cond.in) && cond.in.includes(cur);
  return true;
}

/**
 * Given a node's schema + a proposed config, drop any values whose field is
 * now hidden by `show_if`. Non-schema keys are left untouched.
 */
export function pruneHiddenConfig(schema, config) {
  const out = {};
  for (const [k, v] of Object.entries(config || {})) {
    const field = (schema || []).find((f) => f.key === k);
    if (!field || fieldVisible(field, config)) out[k] = v;
  }
  return out;
}
