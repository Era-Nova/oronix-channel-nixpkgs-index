"""Builds the index of a nixpkgs revision from nix-eval-jobs output.

One row per evaluated attribute: attribute, package name, version, description, store path,
sorted by attribute. The index depends only on the revision; whether cache.nixos.org already serves a
path is checked by the client when it installs.
"""
import json
import sys


def parse_drv_name(name):
    # builtins.parseDrvName: the version starts after the first dash not followed by a letter.
    for i, c in enumerate(name):
        if c == "-" and i + 1 < len(name) and not name[i + 1].isalpha():
            return name[:i], name[i + 1:]
    return name, ""


def installed_path(job):
    outputs = job["outputs"]
    wanted = (job.get("meta") or {}).get("outputsToInstall") or list(outputs)
    return outputs.get(wanted[0]) or next(iter(outputs.values()))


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
            pname, version = parse_drv_name(job["name"])
            rows[job["attr"]] = (pname, version, " ".join(desc.split()), installed_path(job))
    with open(out_file, "w") as f:
        for attr in sorted(rows):
            f.write("\t".join((attr,) + rows[attr]) + "\n")
    print("attributes %d" % len(rows))


main()
