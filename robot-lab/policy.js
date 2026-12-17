// Train a linear action head on the frozen stories260K representation.
const fs = require("node:fs");
const path = require("node:path");
const readline = require("node:readline");
const {Encoder, dot} = require("./model.js");
const file = name => path.join(__dirname, name);
const binary = name => Uint8Array.from(fs.readFileSync(file("model/" + name))).buffer;
const encoder = new Encoder(binary("stories260K.bin"), binary("tok512.bin"));

function train(examples) {
  const samples = Object.entries(examples).flatMap(([label, texts]) =>
    texts.map(text => ({label, x: encoder.encode(text)})));
  const weights = Object.fromEntries(Object.keys(examples).map(label => [label, Array(64).fill(0)]));
  // Least mean squares on unit vectors, with one target per action.
  for (let epoch = 0; epoch < 350; epoch++) {
    for (const {label, x} of samples) {
      for (const [name, w] of Object.entries(weights)) {
        const error = Number(name === label) - dot(x, w);
        for (let j = 0; j < w.length; j++) w[j] += 0.35 * error * x[j];
      }
    }
  }
  return weights;
}

function decide(weights, text) {
  const x = encoder.encode(text);
  const scores = Object.entries(weights).map(([action, w]) => [action, dot(x,w)]);
  scores.sort((a,b) => b[1] - a[1]);
  return {action: scores[0][0], scores: Object.fromEntries(scores)};
}

if (process.argv[2] === "train") {
  const examples = require("./scenarios.json");
  const heads = {};
  for (const [task, data] of Object.entries(examples)) {
    heads[task] = train(data);
    for (const [label, texts] of Object.entries(data)) {
      for (const text of texts)
        if (decide(heads[task], text).action !== label) throw Error(text);
    }
  }
  fs.writeFileSync(file("model/heads.tmp"), JSON.stringify(heads, null, 2));
  fs.renameSync(file("model/heads.tmp"), file("model/heads.json"));
} else {
  const heads = require("./model/heads.json");
  readline.createInterface({input: process.stdin}).on("line", line => {
    try {
      const {task, text} = JSON.parse(line);
      const start = performance.now();
      const result = decide(heads[task], text);
      console.log(JSON.stringify({...result, ms: performance.now() - start}));
    } catch (error) {
      console.log(JSON.stringify({error: error.message}));
    }
  });
}
