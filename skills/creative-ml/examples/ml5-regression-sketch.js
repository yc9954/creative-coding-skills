// Wekinator-style live training in the browser: p5.js 2.x + ml5.js 1.x neuralNetwork (regression).
// Record: hold a number key 1-4 to store the mouse position with that key's preset of 2 parameters.
// Train: press T. Play: the trained model maps mouse position -> (size, hue) continuously.
// index.html: <script src="https://cdn.jsdelivr.net/npm/p5@2.0.3/lib/p5.min.js"></script>
//             <script src="https://unpkg.com/ml5@1/dist/ml5.min.js"></script>  then this file.
// Code-only here: checked with `node --check` and API names against the ml5@1.5.1 package; not run in a browser.
let nn, trained = false, out = { size: 0.5, hue: 0.5 }, nSamples = 0, predicting = false;
const PRESETS = { '1': [0.1, 0.0], '2': [0.9, 0.25], '3': [0.3, 0.6], '4': [0.7, 0.9] };

async function setup() {
  createCanvas(640, 480);
  colorMode(HSB, 1);
  ml5.setBackend('webgl');
  nn = ml5.neuralNetwork({ task: 'regression', debug: true });
}

function draw() {
  background(0, 0, 0.1);
  const x = mouseX / width, y = mouseY / height;
  if (keyIsPressed && PRESETS[key]) {                      // record examples while the key is held
    nn.addData([x, y], PRESETS[key]); nSamples++;
  }
  if (trained && !predicting) {
    predicting = true;
    nn.predict([x, y], (results) => {                       // ml5 1.x: callback(results), [{value, label}, ...]
      out = { size: results[0].value, hue: results[1].value }; predicting = false;
    });
  }
  noStroke(); fill(out.hue, 0.8, 1);
  circle(mouseX, mouseY, 40 + out.size * 300);
  fill(1); text(`${nSamples} examples  ${trained ? 'model running' : 'hold 1-4 to record, T to train'}`, 10, 20);
}

function keyPressed() {
  if (key === 't' && nSamples > 10) {
    nn.normalizeData();
    nn.train({ epochs: 60, batchSize: 32 }, () => { trained = true; });
  }
}
