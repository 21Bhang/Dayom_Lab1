// Mirror nuer_bpe.py, reserving 256–258 for the dialogue controls.
function makeEncoder(merges) {
  const ranks = new Map();
  const vocab = Array.from({length: 256}, (_, i) => [i]);
  merges.forEach(([a, b], i) => {
    ranks.set(a + "," + b, 259 + i);
    vocab[259 + i] = vocab[a].concat(vocab[b]);
  });
  const utf8 = new TextEncoder();
  return text => {
    // Python whitespace includes U+001C through U+001F.
    const pieces = text.match(/ ?[^\p{White_Space}\x1c-\x1f]+|[\p{White_Space}\x1c-\x1f]/gu) || [];
    return pieces.flatMap(piece => {
      let seq = Array.from(utf8.encode(piece));
      while (seq.length > 1) {
        const pair = i => ranks.get(seq[i] + "," + seq[i + 1]);
        let best = Infinity;
        for (let i = 0; i + 1 < seq.length; i++) best = Math.min(best, pair(i) ?? Infinity);
        if (!Number.isFinite(best)) break;
        const next = [];
        for (let i = 0; i < seq.length; i++) {
          if (pair(i) === best) { next.push(best); i++; }
          else next.push(seq[i]);
        }
        seq = next;
      }
      return seq.map(id => ({id, bytes: vocab[id]}));
    });
  };
}
if (typeof module !== "undefined") module.exports = makeEncoder;
