"""KV store client supporting Upstash REST API or local persistent JSON storage (for EC2 + S3)."""
import fnmatch
import json
import os
import threading
import time
from pathlib import Path
import httpx

_LOCK = threading.RLock()


def kv_config():
    url = os.getenv("KV_REST_API_URL") or os.getenv("UPSTASH_REDIS_REST_URL") or ""
    tok = os.getenv("KV_REST_API_TOKEN") or os.getenv("UPSTASH_REDIS_REST_TOKEN") or ""
    return (url.rstrip("/"), tok) if url and tok else None


def local_kv_path() -> Path | None:
    p = os.getenv("RLVNT_KV_PATH", "").strip()
    return Path(p) if p else None


class KVError(RuntimeError):
    pass


def available() -> bool:
    return kv_config() is not None or local_kv_path() is not None


def _read_store(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception as e:
        raise KVError(f"Local KV read failed: {e}") from e


def _write_store(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def _prune(data: dict, now: float) -> bool:
    expired = [k for k, entry in data.items() if entry.get("exp") is not None and entry["exp"] <= now]
    for k in expired:
        del data[k]
    return bool(expired)


def _local_cmd(*args):
    path = local_kv_path()
    if not path:
        raise KVError("KV not configured")
    if not args:
        raise KVError("Empty KV command")

    op = str(args[0]).upper()
    now = time.time()

    with _LOCK:
        data = _read_store(path)
        dirty = _prune(data, now)

        if op == "GET":
            entry = data.get(str(args[1]))
            res = entry["v"] if entry else None

        elif op == "SET":
            key, val = str(args[1]), str(args[2])
            exp = None
            if len(args) >= 5 and str(args[3]).upper() == "EX":
                exp = now + int(args[4])
            data[key] = {"v": val, "exp": exp}
            dirty, res = True, "OK"

        elif op == "DEL":
            deleted = 0
            for k in args[1:]:
                if str(k) in data:
                    del data[str(k)]
                    deleted += 1
            dirty, res = (deleted > 0 or dirty), deleted

        elif op == "INCR":
            key = str(args[1])
            cur = int(data[key]["v"]) if key in data else 0
            nxt = cur + 1
            exp = data[key]["exp"] if key in data else None
            data[key] = {"v": str(nxt), "exp": exp}
            dirty, res = True, nxt

        elif op == "EXPIRE":
            key, sec = str(args[1]), int(args[2])
            if key in data:
                data[key]["exp"] = now + sec
                dirty, res = True, 1
            else:
                res = 0

        elif op == "TTL":
            key = str(args[1])
            if key not in data:
                res = -2
            elif data[key].get("exp") is None:
                res = -1
            else:
                res = max(1, int(data[key]["exp"] - now))

        elif op == "MGET":
            res = [data[str(k)]["v"] if str(k) in data else None for k in args[1:]]

        elif op == "SCAN":
            pattern = "*"
            for i in range(2, len(args) - 1):
                if str(args[i]).upper() == "MATCH":
                    pattern = str(args[i + 1])
            matched = [k for k in data.keys() if fnmatch.fnmatchcase(k, pattern)]
            res = ["0", matched]

        else:
            raise KVError(f"Unsupported local KV command: {op}")

        if dirty:
            _write_store(path, data)
        return res


def cmd(*args, timeout: float = 4.0):
    cfg = kv_config()
    if not cfg:
        return _local_cmd(*args)
    url, tok = cfg
    try:
        r = httpx.post(url, headers={"Authorization": f"Bearer {tok}"}, json=[str(a) for a in args], timeout=timeout)
        data = r.json()
    except Exception as e:
        raise KVError(f"KV unreachable: {type(e).__name__}") from e
    if r.status_code >= 300 or "error" in data:
        raise KVError(f"KV error {r.status_code}")
    return data.get("result")