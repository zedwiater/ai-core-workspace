#!/usr/bin/env python3
"""cli_index.py — AI Core CLI semantic index (lexical, stdlib only).

PLAIN: The headless CLI distro's searchable memory of its guidance
corpus. It splits each corpus document on its '## ' headings (the same
split the dashboard's semantic_index.py uses for basis documents),
indexes the chunks with TF-IDF vectors built from the local text, and
answers queries with the matching records — each hit carries its
source file and heading so it can be followed back to the document.

PRECISE / HONEST SCOPE: the dashboard index (george-lab/dashboard/
semantic_index.py) embeds with a local nomic-embed-text seat. A
floor-class machine has no seat, so this CLI version is LEXICAL
TF-IDF over the same chunking — no embedder, no network, no model.
It is labeled lexical everywhere it reports itself; it does not
claim embedding semantics it does not have.

Usage:
  cli_index.py build --corpus DIR --out FILE
  cli_index.py search --index FILE "<query>" [k]
  cli_index.py stats --index FILE
"""
import json, math, os, re, sys
from collections import Counter

TOKEN = re.compile(r"[a-z0-9][a-z0-9\-']+")
STOP = set("the a an and or of to in is are for on with as by at from it its this that be".split())

def tokens(text):
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP and len(t) > 1]

def chunk_file(path):
    text = open(path, encoding="utf-8", errors="replace").read()
    parts, title, buf = [], os.path.basename(path), []
    def flush():
        body = "\n".join(buf).strip()
        if body:
            parts.append({"source": os.path.basename(path), "heading": title, "text": body[:1500]})
    for line in text.splitlines():
        if line.startswith("## "):
            flush(); buf = []; title = line[3:].strip()
        elif line.startswith("# "):
            title = line[2:].strip()
        else:
            buf.append(line)
    flush()
    return parts

def build(corpus, out):
    chunks = []
    for name in sorted(os.listdir(corpus)):
        if name.endswith(".md"):
            chunks.extend(chunk_file(os.path.join(corpus, name)))
    df = Counter()
    for c in chunks:
        for t in set(tokens(c["heading"] + " " + c["text"])):
            df[t] += 1
    n = max(len(chunks), 1)
    idf = {t: math.log((n + 1) / (d + 1)) + 1.0 for t, d in df.items()}
    records = []
    for i, c in enumerate(chunks):
        tf = Counter(tokens(c["heading"] + " " + c["text"]))
        vec = {t: (1 + math.log(f)) * idf.get(t, 1.0) for t, f in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        records.append({"id": f"{c['source']}#{i}", "source": c["source"],
                        "heading": c["heading"], "text": c["text"],
                        "vec": {t: round(v / norm, 5) for t, v in vec.items()}})
    data = {"kind": "lexical-tfidf", "embedder": None, "chunks": len(records),
            "idf": {t: round(v, 5) for t, v in idf.items()}, "records": records}
    with open(out, "w") as f:
        json.dump(data, f)
    return data

def search(index_file, query, k=5):
    data = json.load(open(index_file))
    idf = data["idf"]
    qtf = Counter(tokens(query))
    qvec = {t: (1 + math.log(f)) * idf.get(t, 1.0) for t, f in qtf.items()}
    qnorm = math.sqrt(sum(v * v for v in qvec.values())) or 1.0
    qvec = {t: v / qnorm for t, v in qvec.items()}
    hits = []
    for r in data["records"]:
        score = sum(qvec.get(t, 0.0) * v for t, v in r["vec"].items())
        if score > 0:
            hits.append({"score": round(score, 4), "source": r["source"],
                         "heading": r["heading"],
                         "snippet": " ".join(r["text"].split())[:240]})
    hits.sort(key=lambda h: -h["score"])
    return {"query": query, "kind": data["kind"], "hits": hits[:k]}

def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); return 2
    def opt(name, default=None):
        return a[a.index(name) + 1] if name in a else default
    if a[0] == "build":
        d = build(opt("--corpus"), opt("--out"))
        print(json.dumps({"built": d["chunks"], "kind": d["kind"], "out": opt("--out")}))
    elif a[0] == "search":
        rest = [x for x in a[1:] if x != "--index" and x != opt("--index")]
        k = 5
        if rest and rest[-1].isdigit():
            k = int(rest.pop())
        print(json.dumps(search(opt("--index"), rest[-1] if rest else "", k), indent=1))
    elif a[0] == "stats":
        d = json.load(open(opt("--index")))
        print(json.dumps({"kind": d["kind"], "chunks": d["chunks"], "terms": len(d["idf"])}))
    return 0

if __name__ == "__main__":
    sys.exit(main())
