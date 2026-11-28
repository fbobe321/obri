"""Lightweight, dependency-free retrievers over the ORI registries.

Two retrievers, both numpy-only (scikit-learn / sentence-transformers are NOT
installed in this container and the PRD forbids downloading heavy models that
risk blocking):

  * BM25Retriever  -- Okapi BM25 keyword/lexical baseline.
  * TfidfRetriever -- TF-IDF cosine "semantic-lite" retriever with a small,
    hand-curated domain synonym expansion (connectome->wiring, falsified->
    negative, etc.). This is an HONEST label: it is TF-IDF + query expansion,
    NOT a learned embedding model. We report which retriever was used.

A "document" is one registry record (experiment or finding) flattened to text.
"""

from __future__ import annotations

import json
import math
import os
import re
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REG = os.path.normpath(os.path.join(HERE, "..", "registry"))

# Small domain synonym map for TF-IDF query expansion. Deliberately tiny and
# transparent -- it encodes OBRI vocabulary, not a black-box embedding.
SYNONYMS = {
    "connectome": ["wiring", "connectivity", "anatomy", "structural"],
    "wiring": ["connectome", "connectivity"],
    "falsified": ["negative", "fails", "does not beat", "refuted"],
    "duplicate": ["prior", "already", "repeat", "redundant"],
    "memory": ["engram", "learned", "retention", "stored"],
    "calcium": ["gcamp", "ca", "fluorescence", "dff"],
    "cross-session": ["cross-day", "across-session", "week-apart", "longitudinal"],
    "identity": ["individual", "subject-specific", "same-animal"],
    "accessible": ["open", "license", "available", "auth-gated"],
    "plasticity": ["learning", "ltp", "ltd", "synaptic"],
    "fly": ["drosophila", "epg", "mushroom-body", "mb", "central-complex"],
    "worm": ["elegans", "nematode"],
    "zebrafish": ["fish", "larval", "hindbrain"],
    "checkpoint": ["serialize", "reconstruct", "restore"],
    "weight": ["efficacy", "gain", "strength"],
    "preserved": ["preservation", "fixation", "tissue", "static"],
    "release": ["presynaptic", "probability", "pr", "vesicle"],
}

_WORD = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)?")


def tokenize(text):
    return _WORD.findall(text.lower())


def expand_query(tokens):
    out = list(tokens)
    for t in tokens:
        for syn in SYNONYMS.get(t, []):
            out.extend(tokenize(syn))
    return out


def load_corpus():
    """Return (ids, docs, meta) for experiment + finding records."""
    ids, docs, meta = [], [], []
    for fn, kind in (("experiments.jsonl", "experiment"),
                     ("findings.jsonl", "finding")):
        path = os.path.join(REG, fn)
        if not os.path.exists(path):
            continue
        for line in open(path):
            r = json.loads(line)
            if kind == "experiment":
                text = " ".join([
                    r.get("id", ""), r.get("title", ""), r.get("question", ""),
                    r.get("method_summary", ""),
                    " ".join(d["id"] + " " + d["name"] for d in r.get("datasets", [])),
                    str(r.get("primary_metric", {})),
                    r.get("evidence_class", ""), r.get("verdict", ""),
                    r.get("key_limitation", ""), r.get("program", ""),
                ])
            else:
                text = " ".join([r.get("id", ""), r.get("claim", ""),
                                 r.get("experiment_id", ""),
                                 r.get("evidence_class", ""), r.get("polarity", "")])
            ids.append(r["id"])
            docs.append(text)
            meta.append({"kind": kind, "record": r})
    return ids, docs, meta


class BM25Retriever:
    """Okapi BM25 (k1=1.5, b=0.75)."""

    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.doc_tokens = [tokenize(d) for d in docs]
        self.N = len(docs)
        self.doc_len = np.array([len(t) for t in self.doc_tokens], dtype=float)
        self.avgdl = self.doc_len.mean() if self.N else 0.0
        df = Counter()
        for toks in self.doc_tokens:
            for t in set(toks):
                df[t] += 1
        self.idf = {t: math.log(1 + (self.N - n + 0.5) / (n + 0.5))
                    for t, n in df.items()}
        self.tf = [Counter(t) for t in self.doc_tokens]

    def scores(self, query):
        q = tokenize(query)
        s = np.zeros(self.N)
        for i in range(self.N):
            dl = self.doc_len[i]
            denom_norm = self.k1 * (1 - self.b + self.b * dl / (self.avgdl or 1))
            for t in q:
                if t not in self.idf:
                    continue
                f = self.tf[i].get(t, 0)
                if f == 0:
                    continue
                s[i] += self.idf[t] * (f * (self.k1 + 1)) / (f + denom_norm)
        return s


class TfidfRetriever:
    """TF-IDF cosine with transparent domain synonym query expansion."""

    def __init__(self, docs):
        self.doc_tokens = [tokenize(d) for d in docs]
        self.N = len(docs)
        vocab = {}
        for toks in self.doc_tokens:
            for t in set(toks):
                vocab[t] = vocab.get(t, 0) + 1
        self.vocab = {t: i for i, t in enumerate(sorted(vocab))}
        self.idf = np.zeros(len(self.vocab))
        for t, df in vocab.items():
            self.idf[self.vocab[t]] = math.log((1 + self.N) / (1 + df)) + 1.0
        self.mat = np.zeros((self.N, len(self.vocab)))
        for i, toks in enumerate(self.doc_tokens):
            tf = Counter(toks)
            for t, f in tf.items():
                j = self.vocab[t]
                self.mat[i, j] = f * self.idf[j]
        norms = np.linalg.norm(self.mat, axis=1)
        norms[norms == 0] = 1.0
        self.mat = self.mat / norms[:, None]

    def _vec(self, tokens):
        v = np.zeros(len(self.vocab))
        tf = Counter(tokens)
        for t, f in tf.items():
            j = self.vocab.get(t)
            if j is not None:
                v[j] = f * self.idf[j]
        n = np.linalg.norm(v)
        return v / n if n else v

    def scores(self, query):
        q = expand_query(tokenize(query))
        return self.mat @ self._vec(q)


def rank(retriever, query, ids, k=None):
    s = retriever.scores(query)
    order = np.argsort(-s)
    if k:
        order = order[:k]
    return [(ids[i], float(s[i])) for i in order]
