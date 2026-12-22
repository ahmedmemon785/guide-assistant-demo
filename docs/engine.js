// Browser port of assistant.py: same tokenizer, BM25, bonuses and refusal rules.
// Runs fully client-side, so hosting it costs nothing and no API is called.
(function (root) {
  const STOP = new Set(("a an and are as at be but by can do does for from has have how i if in is it its my of on or our " +
    "so that the their then there these they this to was we what when where which who why will with " +
    "you your not no into than too very just about after before again any all each more most other " +
    "some such only own same should would could been being were also get got use used using").split(" "));
  const HUMAN = /\b(how much (does|do|would|will) .{0,40}(cost|charge)|how much (do|would) you|(would|do|will) you charge|your (price|pricing|rates?|fees?|quote|availability)|quote|hire (you|ahmed|your team)|are you available|refund on my|your invoice|my invoice with|billing terms|your terms|nda|discount|(sign|draft|send) (a|the) contract)\b/i;
  const CONTACT = "https://integrationdoctor.com/contact";
  const P = { k1: 1.5, b: 0.75, titleBonus: 1.5, headBonus: 0.5, minCoverage: 0.5, minScore: 3.0, maxUnknown: 0.25 };

  function stem(w) {
    for (const s of ["ing", "ed", "es", "s"]) if (w.length > s.length + 3 && w.endsWith(s)) return w.slice(0, -s.length);
    return w;
  }
  function tokenize(t) {
    return (t.toLowerCase().match(/[a-z0-9]+/g) || []).filter(w => !STOP.has(w) && w.length > 1).map(stem);
  }

  function build(chunks) {
    const docs = chunks.map(c => tokenize(c.title + " " + c.heading + " " + c.text));
    const titles = chunks.map(c => new Set(tokenize(c.title)));
    const heads = chunks.map(c => new Set(tokenize(c.heading)));
    const avg = docs.reduce((a, d) => a + d.length, 0) / docs.length;
    const df = {};
    docs.forEach(d => new Set(d).forEach(t => { df[t] = (df[t] || 0) + 1; }));
    const n = docs.length, idf = {};
    for (const t in df) idf[t] = Math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5));
    const tf = docs.map(d => { const m = {}; d.forEach(t => { m[t] = (m[t] || 0) + 1; }); return m; });
    return { chunks, docs, titles, heads, avg, idf, tf };
  }

  function search(ix, query, k) {
    const terms = tokenize(query), scored = [];
    ix.tf.forEach((counts, i) => {
      const len = ix.docs[i].length; let score = 0;
      for (const t of terms) {
        const f = counts[t] || 0;
        if (f) score += ix.idf[t] * f * (P.k1 + 1) / (f + P.k1 * (1 - P.b + P.b * len / ix.avg));
      }
      if (score > 0) {
        for (const t of new Set(terms)) {
          if (ix.titles[i].has(t)) score += P.titleBonus * (ix.idf[t] || 0);
          if (ix.heads[i].has(t)) score += P.headBonus * (ix.idf[t] || 0);
        }
        scored.push([score, i]);
      }
    });
    scored.sort((a, b) => b[0] - a[0]);
    return { terms, hits: scored.slice(0, k).map(([s, i]) => [s, ix.chunks[i], ix.tf[i]]) };
  }

  const UNKNOWN = "I don't know. This isn't covered in the guides. You can ask a person here: " + CONTACT;
  function ask(ix, q) {
    if (HUMAN.test(q)) return { kind: "human", text: "That one needs a person (pricing, billing or contract). Please ask here: " + CONTACT, sources: [] };
    const { terms, hits } = search(ix, q, 3);
    if (!hits.length || !terms.length) return { kind: "unknown", text: UNKNOWN, sources: [] };
    const [score, , counts] = hits[0];
    const uniq = [...new Set(terms)];
    const coverage = uniq.filter(t => counts[t]).length / uniq.length;
    const unknown = uniq.filter(t => !(t in ix.idf)).length / uniq.length;
    if (score < P.minScore || coverage < P.minCoverage || unknown >= P.maxUnknown) return { kind: "unknown", text: UNKNOWN, sources: [] };
    const passages = hits.slice(0, 2).filter(h => h[0] >= 0.6 * score).map(h => h[1]);
    const sources = [...new Set(passages.map(p => p.url))];
    return { kind: "answer", passages, sources, text: "" };
  }

  root.GuideAssistant = { build, ask, tokenize };
})(typeof window !== "undefined" ? window : globalThis);
