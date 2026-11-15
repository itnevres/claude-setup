export type Tick = number

declare module 'claude-code' {
  interface PluginState {
    'delegate-chain': { tick: Tick; out: string }
  }
}
