import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { Last } from '../types'

const calls = atom({ plugin: 'session-budget', key: 'calls' } as const, 0)
const last = atom({ plugin: 'session-budget', key: 'last' } as const, null as Last)

// Thresholds from ~/.claude/CLAUDE.md session-length rule.
const AMBER_CALLS = 150
const RED_CALLS = 200
const AMBER_TOKENS = 200_000

export const register: Register = on => {
  let startUsd = 0
  let startMs = 0

  on('turn.start', async ($, e, next) => {
    startUsd = (await $.session.usage()).cost.usd
    startMs = await $.clock.now()
    return next(e)
  })

  on('tool.call', async ($, e, next) => {
    if (e.agentId === undefined) await update($, calls, n => n + 1)
    return next(e)
  }).catch(($, e, next) => next(e))

  on('turn.complete', async ($, e, next) => {
    if (startMs === 0) return next(e) // no start seen (reload mid-turn): show nothing wrong
    const usd = (await $.session.usage()).cost.usd - startUsd
    const seconds = Math.round(((await $.clock.now()) - startMs) / 1000)
    await update($, last, () => ({ usd, seconds }))
    startMs = 0
    return next(e)
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)
    const n = await read($, calls)
    const l = await read($, last)
    const u = await $.session.usage()
    const tokens = u.context.tokens ?? 0
    const color =
      n >= RED_CALLS ? 'red' : n >= AMBER_CALLS || tokens >= AMBER_TOKENS ? 'yellow' : undefined
    const { Box, Text } = $.ui.resolve(e)
    const rest = await next(e) // keep other mods' bands (delegate-chain button)
    const parts = [
      `$${u.cost.usd.toFixed(2)}`,
      l && `last $${l.usd.toFixed(2)}`,
      l && (l.seconds >= 60 ? `${Math.floor(l.seconds / 60)}m${l.seconds % 60}s` : `${l.seconds}s`),
      `${n} calls`,
      `${Math.round(tokens / 1000)}k ctx`,
    ].filter(Boolean)
    return (
      <Box>
        <Text color={color} dimColor={!color}>
          {parts.join(' · ')}
        </Text>
      </Box>
    )
  })
}
