"""쪽 검색: 벡터(dense), 키워드(BM25), 둘을 섞은 하이브리드(RRF)

모든 방식은 질문 속 부품의 문서 안에서만 찾는다. 검색어 하나마다 상위 k쪽.
  dense : 쪽 임베딩과 검색어 임베딩의 코사인 유사도
  bm25  : Okapi BM25 (k1 = 1.5, b = 0.75). 부품 번호·파라미터 이름처럼 글자가 정확히 같아야 하는 검색에 강함
  hybrid: 두 순위를 Reciprocal Rank Fusion으로 합침. 점수 = Σ 1 / (60 + 순위)
  hybrid-tbl: hybrid에 세 번째 순위를 더함 — 사양 표(MIN·TYP·MAX 머리글)가 있는 쪽을 BM25 순으로 앞에, 나머지를 뒤에.
              값을 찾는 검색어가 'dropout'이 많이 나오는 설명 쪽보다 표가 있는 쪽을 고르게 하려는 것
"""
import math
import re
from collections import Counter

import numpy as np

TOKEN = re.compile(r"[a-z0-9θψ]+(?:\.[0-9]+)?")


def tokens(text):
    return TOKEN.findall(text.lower())


class BM25:
    def __init__(self, texts, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(tokens(t)) for t in texts]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = sum(self.len) / max(len(self.len), 1)
        df = Counter(w for c in self.tf for w in c)
        n = len(texts)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}

    def scores(self, query):
        out = np.zeros(len(self.tf))
        for w in set(tokens(query)):
            if w not in self.idf:
                continue
            for i, c in enumerate(self.tf):
                f = c.get(w, 0)
                if f:
                    out[i] += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return out


class Retriever:
    """pages: [(doc, page, text)], vecs: 쪽 임베딩(정규화됨), embed: 검색어 목록 → 벡터 목록,
    table_pages: 사양 표가 있는 (doc, page) 집합 (hybrid-tbl에서 씀)"""

    def __init__(self, pages, vecs, embed, table_pages=()):
        self.pages, self.vecs, self.embed = pages, vecs, embed
        self.table_pages = set(table_pages)
        self.idx = {}
        for i, (d, _, _) in enumerate(pages):
            self.idx.setdefault(d, []).append(i)
        self.bm = {d: BM25([pages[i][2] for i in ix]) for d, ix in self.idx.items()}

    def rank(self, doc, query, qvec, mode):
        """문서 안 쪽 번호를 점수 높은 순으로"""
        ix = self.idx[doc]
        dense = np.argsort(-(self.vecs[ix] @ np.asarray(qvec, dtype=np.float32)))
        if mode == "dense":
            order = dense
        else:
            bm = np.argsort(-self.bm[doc].scores(query), kind="stable")
            if mode == "bm25":
                order = bm
            else:
                rankings = [dense, bm]
                if mode == "hybrid-tbl":
                    is_tbl = [(doc, self.pages[ix[j]][1]) in self.table_pages for j in bm]
                    rankings.append([j for j, t in zip(bm, is_tbl) if t] + [j for j, t in zip(bm, is_tbl) if not t])
                rrf = np.zeros(len(ix))
                for ranking in rankings:
                    for r, j in enumerate(ranking):
                        rrf[j] += 1 / (60 + r + 1)
                order = np.argsort(-rrf, kind="stable")
        return [self.pages[ix[j]][1] for j in order]

    def search(self, doc, queries, mode="dense", k=2):
        """검색어별 상위 k쪽 목록"""
        qv = self.embed(queries)
        return [self.rank(doc, q, v, mode)[:k] for q, v in zip(queries, qv)]
