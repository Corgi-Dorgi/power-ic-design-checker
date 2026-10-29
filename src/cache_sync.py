"""API 응답 캐시(out/virtual_run/api_cache.sqlite)를 압축본(api_cache.sqlite.xz)으로 저장소에 보관한다

sqlite 원본은 약 90 MB라 GitHub 한도(100 MB)에 가까워서 저장소에는 xz 압축본(약 23 MB)만 둔다(.gitignore).
캐시는 노트북(OpenAI 키)과 데스크탑(Ollama)이 결과를 주고받는 길이고, 로컬 GPU는 매번 결과가 조금씩 달라
보고한 숫자를 재현하는 유일한 방법이기도 하다.

사용 (루트에서)
  python src/cache_sync.py unpack   git pull 뒤: 압축본을 풀어 로컬 캐시에 합침(로컬에만 있는 응답은 그대로 둠)
  python src/cache_sync.py pack     커밋 전: 로컬 캐시를 압축본으로 씀
합치기는 키(요청) 단위 INSERT OR IGNORE라 두 컴퓨터가 각자 쌓은 응답이 모두 남는다(같은 키는 같은 요청이라 내용이 같음).
"""
import lzma
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "out" / "virtual_run" / "api_cache.sqlite"
XZ = DB.with_name(DB.name + ".xz")


def count(path):
    with closing(sqlite3.connect(path)) as c:   # with sqlite3.connect만으로는 연결이 닫히지 않음(Windows에서 파일이 잠김)
        return c.execute("select count(*) from resp").fetchone()[0]


def pack():
    with tempfile.TemporaryDirectory() as d:
        snap = Path(d) / "snap.sqlite"
        with closing(sqlite3.connect(DB)) as src, closing(sqlite3.connect(snap)) as dst:   # 쓰는 중이어도 일관된 사본
            src.backup(dst)
            dst.execute("vacuum")
        with open(snap, "rb") as f, lzma.open(XZ, "wb", preset=6) as out:
            shutil.copyfileobj(f, out, 1 << 20)
        n = count(snap)
    print(f"압축본 {XZ.name}: 응답 {n}개, {XZ.stat().st_size / 1e6:.1f} MB")


def unpack():
    if not XZ.exists():
        sys.exit(f"{XZ} 없음")
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d) / "in.sqlite"
        with lzma.open(XZ, "rb") as f, open(tmp, "wb") as out:
            shutil.copyfileobj(f, out, 1 << 20)
        if not DB.exists():
            shutil.copy(tmp, DB)
            print(f"로컬 캐시 새로 만듦: 응답 {count(DB)}개")
            return
        before = count(DB)
        with closing(sqlite3.connect(DB)) as c:
            c.execute("attach database ? as other", (str(tmp),))
            c.execute("insert or ignore into resp select * from other.resp")
            c.commit()
            c.execute("detach database other")
        print(f"로컬 캐시에 합침: {before}개 → {count(DB)}개")


if __name__ == "__main__":
    {"pack": pack, "unpack": unpack}[sys.argv[1] if len(sys.argv) > 1 else ""]()
