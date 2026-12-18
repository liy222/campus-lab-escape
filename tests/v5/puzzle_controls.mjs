// Select by the public ID without interpolating it into a CSS selector; verify player-facing text too.
export async function sequenceButton(page, board, id) {
  const device = board.devices.find(device => device.device_id === id);
  if (!device) throw Error('Sequence device is absent from the public board');
  const buttons = page.locator('.v5-sequence-buttons button[data-device-id]');
  const indices = await buttons.evaluateAll((nodes, value) => nodes.flatMap((node, index) =>
    node.getAttribute('data-device-id') === value ? [index] : []), id);
  if (indices.length !== 1) throw Error('Expected exactly one public sequence device button');
  const button = buttons.nth(indices[0]);
  const display = text => text.replace(/\bdevice_([a-d])\b/g, (_, letter) => `设备 ${letter.toUpperCase()}`);
  const parts = [display(device.symbol), display(device.label)].filter(Boolean);
  const expected = [...new Set(parts)].join(' ');
  if ((await button.innerText()).trim() !== expected) throw Error('Sequence device label does not match public vocabulary');
  return button;
}
