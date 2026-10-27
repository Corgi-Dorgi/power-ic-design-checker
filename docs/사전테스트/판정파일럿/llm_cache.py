"""API 호출 캐시와 토큰 기록

요청 내용(모델·메시지·옵션)이 같으면 SQLite에 저장해 둔 응답을 돌려줘서 다시 돈을 내지 않는다.
채점 코드만 바꿔 다시 돌릴 때나 중단된 실행을 이어 갈 때 쓴다.
호출마다 입력·출력 토큰과 예상 비용을 돌려주며, 캐시에서 나온 응답은 비용 0으로 센다.
"""
import hashlib
import json
import os
import sqlite3
import threading
from pathlib import Path

# API 키를 찾는 순서: 환경 변수 → 프로젝트 루트의 .env → 예전 노트북 경로. 키 파일은 Git에 올리지 않음(.gitignore)
KEY_FILES = [Path(__file__).resolve().parents[3] / ".env", Path(r"C:\Project\.env")]


def api_key():
    if os.environ.get("OPENAI_API_KEY"):
        return os.environ["OPENAI_API_KEY"]
    for f in KEY_FILES:
        if f.exists():
            for line in f.read_text(encoding="utf-8").splitlines():
                if line.startswith("OPENAI_API_KEY"):
                    return line.split("=", 1)[1].strip().strip('"\'')
    raise SystemExit("OPENAI_API_KEY가 없음: 환경 변수로 주거나 프로젝트 루트에 .env를 만드세요(.env.example 참고)")


# 100만 토큰당 달러 (입력, 출력). 모르는 모델은 비용을 None으로 둔다
PRICE = {"gpt-4o-mini": (0.15, 0.60), "text-embedding-3-small": (0.02, 0.0)}


def cost(model, tin, tout):
    p = PRICE.get(model)
    return None if p is None else (tin * p[0] + tout * p[1]) / 1e6


class Cache:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        self.busy = {}   # 요청 키 → 잠금. 같은 요청이 동시에 오면 하나만 호출하고 나머지는 그 응답을 씀
        with self.lock:
            self.db.execute("CREATE TABLE IF NOT EXISTS resp (key TEXT PRIMARY KEY, body TEXT)")
            self.db.commit()

    def _get(self, key):
        with self.lock:
            row = self.db.execute("SELECT body FROM resp WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def _put(self, key, body):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO resp VALUES (?, ?)", (key, json.dumps(body, ensure_ascii=False)))
            self.db.commit()

    @staticmethod
    def key(kind, req):
        return hashlib.sha256((kind + json.dumps(req, ensure_ascii=False, sort_keys=True)).encode("utf-8")).hexdigest()

    def chat(self, client, rep=0, **req):
        """chat.completions 호출. 반환: (본문, {"모델", "입력토큰", "출력토큰", "비용_USD", "캐시"})
        rep: 반복 측정 번호. 0이 아니면 캐시 열쇠에만 넣어(요청에는 안 보냄) 같은 요청도 반복마다 새로 호출하고 따로 기록함"""
        k = self.key("chat", {**req, "_rep": rep} if rep else req)
        with self.lock:
            busy = self.busy.setdefault(k, threading.Lock())
        with busy:
            return self._chat(client, k, req)

    def _chat(self, client, k, req):
        hit = self._get(k)
        if hit is None:
            r = client.chat.completions.create(**req)
            hit = {"text": r.choices[0].message.content, "in": r.usage.prompt_tokens, "out": r.usage.completion_tokens}
            self._put(k, hit)
            used = (hit["in"], hit["out"], cost(req["model"], hit["in"], hit["out"]), False)
        else:
            used = (hit["in"], hit["out"], 0.0, True)
        return hit["text"], dict(zip(("입력토큰", "출력토큰", "비용_USD", "캐시"), used), 모델=req["model"])

    def web(self, client, **req):
        """responses 호출(웹검색). 반환: (본문, 검색했는지, 사용량). 웹검색 도구 요금은 비용에 넣지 않음"""
        k = self.key("web", req)
        hit = self._get(k)
        fresh = hit is None
        if fresh:
            r = client.responses.create(**req)
            hit = {"text": r.output_text, "searched": any(o.type == "web_search_call" for o in r.output),
                   "in": r.usage.input_tokens, "out": r.usage.output_tokens}
            self._put(k, hit)
        c = cost(req["model"], hit["in"], hit["out"]) if fresh else 0.0
        return hit["text"], hit["searched"], {"모델": req["model"], "입력토큰": hit["in"], "출력토큰": hit["out"],
                                              "비용_USD": c, "캐시": not fresh}

    def embed(self, client, model, texts):
        """임베딩. 문장마다 따로 캐시하고 없는 것만 요청. 반환: (벡터 목록, 새로 쓴 토큰 수)"""
        keys = [self.key("emb", {"model": model, "text": t}) for t in texts]
        got = {k: self._get(k) for k in keys}
        todo = [(k, t) for k, t in zip(keys, texts) if got[k] is None]
        tokens = 0
        for i in range(0, len(todo), 100):
            part = todo[i:i + 100]
            r = client.embeddings.create(model=model, input=[t for _, t in part])
            tokens += r.usage.total_tokens
            for (k, _), d in zip(part, r.data):
                got[k] = d.embedding
                self._put(k, d.embedding)
        return [got[k] for k in keys], tokens
