// Puck.js (Espruino) sensor beacon: no connection needed. Every 2 s it packs the light level,
// temperature, battery and a button-press counter into BLE manufacturer data under Espruino's
// company ID 0x0590, so any number of computers can read it by scanning (examples/puck_adverts.py).
// Upload from the Espruino Web IDE (espruino.com/ide), then disconnect: Puck.js only advertises
// while nothing is connected. Needs firmware 1v95+ for manufacturerData.
//
// Payload (7 bytes after the 0x0590 company ID):
//   [0] format version (1)   [1] sequence 0..255 (changes every update)
//   [2] light 0..255 (Puck.light() * 255)   [3] temperature, signed, 0.5 degC steps
//   [4] battery %   [5] button presses mod 256   [6] flags: bit0 = button held now
var FORMAT = 1;
var seq = 0, presses = 0;

function clampByte(v) { return Math.max(0, Math.min(255, Math.round(v))); }

function payload() {
  var t = Math.round(E.getTemperature() * 2);          // 0.5 degC steps
  if (t < -128) t = -128; if (t > 127) t = 127;
  return [FORMAT, seq & 255, clampByte(Puck.light() * 255), t & 255,
          clampByte(E.getBattery()), presses & 255, BTN.read() ? 1 : 0];
}

function update() {
  seq = (seq + 1) & 255;
  NRF.setAdvertising({}, {
    manufacturer: 0x0590,
    manufacturerData: payload(),
    interval: 200,          // ms between advertising packets: faster = snappier, shorter battery life
    showName: false         // leave room for data; the 0x0590 ID marks the packet as ours
  });
}

setWatch(function () {
  presses++;
  digitalPulse(LED2, 1, 40);                            // short green blink as feedback
  update();                                             // send the press straight away
}, BTN, { edge: "rising", debounce: 50, repeat: true });

setInterval(update, 2000);
update();
