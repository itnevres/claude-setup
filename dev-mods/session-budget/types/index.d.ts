export type Last = { usd: number; seconds: number } | null

declare module 'claude-code' {
  interface PluginState {
    'session-budget': { calls: number; last: Last }
  }
}
