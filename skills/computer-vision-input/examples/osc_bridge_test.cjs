// WebSocket -> UDP OSC bridge round trip with osc-js (npm i osc-js@2.4.1).
// The same BridgePlugin lets a browser (p5.js, MediaPipe page) reach TouchDesigner/Max/SC over UDP.
// Usage: node osc_bridge_test.cjs   (exit 0 if a /blob/xy message sent by a WS client arrives on UDP)
const OSC = require('osc-js');
const dgram = require('dgram');
const UDP_PORT = 7011, WS_PORT = 8091;

const udp = dgram.createSocket('udp4');           // stands in for TouchDesigner's OSC In CHOP
udp.on('message', (buf) => {
  const m = new OSC.Message();
  m.unpack(new DataView(buf.buffer, buf.byteOffset, buf.byteLength));
  const ok = m.address === '/blob/xy' && Math.abs(m.args[0] - 0.25) < 1e-6 && Math.abs(m.args[1] - 0.75) < 1e-6;
  console.log(`bridge: WS -> UDP ${m.address} ${JSON.stringify(m.args)} -> ${ok ? 'PASS' : 'FAIL'}`);
  process.exit(ok ? 0 : 1);
});
udp.bind(UDP_PORT, () => {
  const bridge = new OSC({ plugin: new OSC.BridgePlugin({
    udpClient: { port: UDP_PORT }, udpServer: { port: 41299 }, wsServer: { port: WS_PORT } }) });
  bridge.open();                                   // WebSocket server for browsers
  setTimeout(() => {                               // a browser would do the same with osc.min.js
    const client = new OSC({ plugin: new OSC.WebsocketClientPlugin({ port: WS_PORT }) });
    client.on('open', () => client.send(new OSC.Message('/blob/xy', 0.25, 0.75)));
    client.open({ port: WS_PORT });
  }, 300);
});
setTimeout(() => { console.log('bridge: timeout -> FAIL'); process.exit(1); }, 5000);
