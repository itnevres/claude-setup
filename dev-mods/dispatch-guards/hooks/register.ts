import type { Register } from 'claude-code'

const LIMIT = 80
const NUDGE = `You have made ${LIMIT}+ tool calls. Stop, commit what passes, and report what is left.`

export const register: Register = on => {
  // 1. Every dispatch names a model. A fork ignores `model`, so it is exempt.
  on('tool.call', { tool: 'Agent' }, ($, e, next) =>
    e.model === undefined && e.subagent_type !== 'fork'
      ? { deny: 'set a model; haiku for sweeps.' }
      : next(e),
  ).catch(($, e, next) => next(e))

  // 2. Count each subagent's calls (module variable: resets on a mod reload, which is fine).
  const counts = new Map<string, number>()
  on('tool.call', async ($, e, next) => {
    const ran = await next(e)
    if (e.agentId === undefined || ran.deny !== undefined) return ran
    const n = (counts.get(e.agentId) ?? 0) + 1
    counts.set(e.agentId, n)
    // at 80, then every 20 after, in case it ignored the first nudge
    if (n >= LIMIT && (n - LIMIT) % 20 === 0) return { ...ran, context: [...(ran.context ?? []), NUDGE] }
    return ran
  }).catch(($, e, next) => next(e))
}
