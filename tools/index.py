"""Builds the index of a nixpkgs revision from nix-eval-jobs output.

Keeps one row per attribute whose installed output is on cache.nixos.org:
attribute, version, description, store path, sorted by attribute.
"""
import http.client
import json
import queue
import sys
import threading

CACHE = "cache.nixos.org"


def parse_version(name):
    # builtins.parseDrvName: the version starts after the first dash not followed by a letter.
    for i, c in enumerate(name):
        if c == "-" and i + 1 < len(name) and not name[i + 1].isalpha():
            return name[i + 1:]
    return ""


def installed_path(job):
    outputs = job["outputs"]
    wanted = (job.get("meta") or {}).get("outputsToInstall") or list(outputs)
    return outputs.get(wanted[0]) or next(iter(outputs.values()))


def cached(paths, workers):
    todo = queue.Queue()
    for p in paths:
        todo.put(p)
    found, lock = set(), threading.Lock()

    def worker():
        conn = http.client.HTTPSConnection(CACHE, timeout=30)
        while True:
            try:
                path = todo.get_nowait()
            except queue.Empty:
                return
            url = "/%s.narinfo" % path[len("/nix/store/"):][:32]
            for attempt in range(5):
                try:
                    conn.request("HEAD", url)
                    resp = conn.getresponse()
                    resp.read()
                    status = resp.status
                except (OSError, http.client.HTTPException):
                    conn.close()
                    conn = http.client.HTTPSConnection(CACHE, timeout=30)
                    continue
                if status in (200, 404):
                    break
            else:
                raise SystemExit("no answer from %s for %s" % (CACHE, path))
            if status == 200:
                with lock:
                    found.add(path)

    threads = [threading.Thread(target=worker) for _ in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return found


def main():
    jobs_file, out_file = sys.argv[1], sys.argv[2]
    rows = {}
    with open(jobs_file) as f:
        for line in f:
            job = json.loads(line)
            # The tests set holds nixpkgs' own test derivations, which are not installable packages.
            if "error" in job or not job.get("outputs") or job["attr"].startswith("tests."):
                continue
            desc = (job.get("meta") or {}).get("description") or ""
            rows[job["attr"]] = (
                parse_version(job["name"]),
                " ".join(desc.split()),
                installed_path(job),
            )
    have = cached({r[2] for r in rows.values()}, 32)
    with open(out_file, "w") as f:
        for attr in sorted(rows):
            version, desc, path = rows[attr]
            if path in have:
                f.write("\t".join((attr, version, desc, path)) + "\n")
    print("attributes %d, on %s %d" % (len(rows), CACHE, sum(r[2] in have for r in rows.values())))


main()
