// p5.js 2.x + ml5.js 1.x hand tracking. UNTESTED IN A BROWSER (no camera here).
// index.html:
//   <script src="https://cdn.jsdelivr.net/npm/p5@2/lib/p5.js"></script>
//   <script src="https://unpkg.com/ml5@1/dist/ml5.js"></script>
//   <script src="ml5-handpose-sketch.js"></script>
// With p5 2.x there is no preload(): ml5 constructors return a Promise, so `await` them in async setup().
// (With p5 1.x, call ml5.handPose() inside preload() instead - ml5 registers it as a preload method.)
// Result per hand: keypoints[21] {x, y, name} in video pixels, keypoints3D, handedness, confidence,
// plus named shortcuts like hand.index_finger_tip {x, y, x3D, y3D, z3D}.
let video, handPose, hands = [];

async function setup() {
  createCanvas(640, 480);
  video = createCapture(VIDEO, { flipped: true });   // mirrored selfie view
  video.size(640, 480);
  video.hide();
  handPose = await ml5.handPose({ maxHands: 2, flipped: true }); // flipped: mirror the keypoints to match
  handPose.detectStart(video, (results) => { hands = results; });
}

function draw() {
  image(video, 0, 0, width, height);
  for (const hand of hands) {
    noStroke(); fill(hand.handedness === 'Left' ? color(255, 0, 200) : color(0, 220, 255));
    for (const k of hand.keypoints) circle(k.x, k.y, 8);
    const t = hand.thumb_tip, i = hand.index_finger_tip;
    const pinch = dist(t.x, t.y, i.x, i.y);
    stroke(255); strokeWeight(3); line(t.x, t.y, i.x, i.y);
    noStroke(); fill(255, 255, 0, 160); circle((t.x + i.x) / 2, (t.y + i.y) / 2, constrain(200 - pinch, 10, 200));
  }
}
