import { expect, test } from 'claude-code/testing'

const BAND = {
  plugin: 'delegate-chain',
  component: 'AbovePrompt',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: false,
    maxRows: 10,
    bodyColumns: 80,
    scroll: { offset: 0, bodyRows: 10 },
    view: {},
  },
} as const

// Stands for whatever draws beneath the mod (the engine, or session-budget's band).
const beneath = (on: Parameters<Parameters<typeof test>[1]>[1]) =>
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)
    return <Text>beneath</Text>
  })

test('the band button opens the pane, no command involved', async ($, on) => {
  beneath(on)
  const opened: string[] = []
  on('ui.open', (_, e) => {
    opened.push(e.id)
    return { value: { isPlaced: true } }
  })

  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...BAND, surface })
    expect(await ui.find({ type: 'Text', text: /beneath/ })).toBeDefined() // the other band part survives
    await ui.press({ key: 'chain' })
    await ui.unmount()
  }

  expect(opened).toEqual(['delegate-chain', 'delegate-chain'])
})

test('a survey keeps the band', async ($, on) => {
  beneath(on)
  const ui = await $.ui.mount({ ...BAND, props: { ...BAND.props, hasSurvey: true }, surface: 'desktop' })
  expect(await ui.findAll({ type: 'Button' })).toHaveLength(0)
  await ui.unmount()
})
