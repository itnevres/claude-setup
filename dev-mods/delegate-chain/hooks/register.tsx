import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Tick } from '../types'

const PANE = 'delegate-chain'
const tick = atom({ plugin: 'delegate-chain', key: 'tick' } as const, 0 as Tick)
const STALL_S = 60 // no heartbeat for this long = stalled (chain.py beats every 10s)
const shownAtom = atom({ plugin: 'delegate-chain', key: 'out' } as const, '')
const QUIET_S = 300 // worktree untouched this long, deep into a hop = worth a look

const dur = (s: number) => (s >= 60 ? `${Math.floor(s / 60)}m${Math.round(s % 60)}s` : `${Math.round(s)}s`)

type Live = { task: string; tier: string; model?: string; hop?: number; hop_start?: number; timeout: number; beat: number; pid: number; changed: number; last_change: number }

async function live($: EngineInterface): Promise<Live[]> {
  let names: string[] = []
  try {
    names = (await $.fs.list(`${await dir($)}/running`)).filter(f => f.name.endsWith('.json')).map(f => f.name)
  } catch {}
  const out: Live[] = []
  for (const n of names) {
    try {
      out.push(JSON.parse(await $.fs.read(`${await dir($)}/running/${n}`)))
    } catch {}
  }
  return out
}

async function isAlive($: EngineInterface, pid: number) {
  try {
    const r = await $.process.run(['tasklist', '/FI', `PID eq ${pid}`, '/NH'])
    return r.stdout.includes(String(pid))
  } catch {
    return true // can't tell: don't cry crashed
  }
}

type Row = Record<string, unknown>

async function dir($: EngineInterface) {
  const home = (await $.env.get('HOME')) ?? (await $.env.get('USERPROFILE'))
  return `${home}/.claude/skills/offload`
}

async function lines($: EngineInterface, name: string): Promise<Row[]> {
  try {
    return (await $.fs.read(`${await dir($)}/${name}`))
      .split('\n')
      .filter(Boolean)
      .map(l => JSON.parse(l) as Row)
  } catch {
    return []
  }
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'chain', description: 'Show delegate chain.py jobs in a pane' })
    $.clock.every(5000, () => void update($, tick, n => n + 1))
    return next(e)
  })

  on('command.run', { command: 'chain' }, async $ => {
    await $.ui.open({ id: PANE, title: 'Delegate chain' })
    return { text: 'Delegate chain pane opened.' }
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const { Box, Button } = $.ui.resolve(e)
    const rest = await next(e)
    return (
      <Box flexDirection="column">
        {rest}
        <Button key="chain-open" label="Chain panel" onPress={() => $.ui.open({ id: PANE, title: 'Delegate chain' })} />
      </Box>
    )
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    await read($, tick) // redraw on the timer
    const { Box, Text, Button } = $.ui.resolve(e)
    const shown = await read($, shownAtom)
    const run = (label: string, flag: string) => async () => {
      await update($, shownAtom, () => `${label}: running...`)
      try {
        const r = await $.process.run(['python', `${await dir($)}/chain.py`, flag])
        await update($, shownAtom, () => `${label} (exit ${r.exitCode})
${(r.stdout + r.stderr).trim()}`)
      } catch (err) {
        await update($, shownAtom, () => `${label} failed: ${String(err)}`)
      }
    }
    const now = await $.clock.now()
    const jobs = await lines($, 'jobs.jsonl')
    const hops = await lines($, 'hops.jsonl')
    let state: { dead?: Record<string, string>; cooldown?: Record<string, number> } = {}
    try {
      state = JSON.parse(await $.fs.read(`${await dir($)}/chain_state.json`))
    } catch {}

    // latest event per task+tier: running = start with no later result
    const latest = new Map<string, Row>()
    for (const j of jobs) latest.set(`${j.task}|${j.tier}`, j)
    const all = [...latest.values()]
    const jobsLive = await live($)
    const alive = await Promise.all(jobsLive.map(j => isAlive($, j.pid)))
    const done = all.filter(j => j.event === 'result').slice(-5).reverse()

    const by = new Map<string, [number, number]>()
    for (const h of hops) {
      const [ok, n] = by.get(String(h.model)) ?? [0, 0]
      by.set(String(h.model), [ok + (h.ok ? 1 : 0), n + 1])
    }
    const models = [...by].sort((a, b) => b[1][0] / b[1][1] - a[1][0] / a[1][1])
    const cool = Object.entries(state.cooldown ?? {}).filter(([, t]) => t * 1000 > now)
    const dead = Object.keys(state.dead ?? {})

    return (
      <Box flexDirection="column">
        <Box>
          <Button key="stats" hotkey="s" onPress={run('Model stats', '--stats')}>Model stats</Button>
          <Button key="test" hotkey="t" onPress={run('Self-test', '--test')}>Self-test</Button>
          <Button key="clear" hotkey="c" onPress={async () => void (await update($, shownAtom, () => ''))}>Clear</Button>
        </Box>
        {shown !== '' && <Text>{shown}</Text>}
        <Text bold>Running ({jobsLive.length})</Text>
        {jobsLive.length === 0 && <Text dimColor>none</Text>}
        {jobsLive.map((j, i) => {
          const beatAge = now / 1000 - j.beat
          const hopAge = now / 1000 - (j.hop_start ?? j.beat)
          const quietFor = now / 1000 - j.last_change
          const state = !alive[i] ? 'CRASHED' : beatAge > STALL_S ? 'STALLED' : 'running'
          const color = state === 'running' ? (hopAge > 120 && quietFor > QUIET_S ? 'yellow' : 'green') : 'red'
          return (
            <Box flexDirection="column">
              <Text color={color}>
                {state} {j.task} [{j.tier}] {j.model ?? '?'} hop {j.hop ?? '?'}
              </Text>
              <Text dimColor>
                {'  '}hop {dur(hopAge)} of {dur(j.timeout)} · beat {dur(beatAge)} ago · {j.changed} files changed
                {j.changed > 0 || quietFor < 3600 ? `, last change ${dur(quietFor)} ago` : ''}
              </Text>
            </Box>
          )
        })}
        <Text bold>Last results</Text>
        {done.length === 0 && <Text dimColor>none yet (jobs.jsonl fills on the next chain.py run)</Text>}
        {done.map(j => (
          <Text dimColor>{String(j.line)}</Text>
        ))}
        <Text bold>Success per model (hops.jsonl)</Text>
        {models.length === 0 && <Text dimColor>no hops yet</Text>}
        {models.map(([m, [ok, n]]) => (
          <Text>{ok}/{n} {m}</Text>
        ))}
        <Text bold>Parked / dead</Text>
        {cool.map(([p, t]) => (
          <Text color="yellow">{p} pool capped until {new Date(t * 1000).toLocaleTimeString()}</Text>
        ))}
        {dead.map(m => (
          <Text color="red">dead: {m}</Text>
        ))}
        {cool.length + dead.length === 0 && <Text dimColor>none (Codex reset time is not recorded by chain.py)</Text>}
      </Box>
    )
  })
}
