# oronix-channel-nixpkgs-index

Index of the `aarch64-linux` packages of nixpkgs (`nixos-unstable`), so Oronix can install a
nixpkgs package by store path without evaluating nixpkgs on the phone.

CI checks the head of `nixos-unstable` every hour. For each new revision it evaluates nixpkgs
with `nix-eval-jobs` and pushes the channel root to the self-signed Cachix cache
`oronix-channel-nixpkgs-index`. Running the workflow by hand with a `rev` input indexes an
older revision.

Public signing key:

```
oronix-channel-nixpkgs-index.cachix.org-1:RBZoWmFH4bEEuK/cUKSMI2imLAUHt/PUETgbBF4IhF8=
```

## Pointer

The `pointer` branch holds the store path of each channel root:

```
https://raw.githubusercontent.com/Era-Nova/oronix-channel-nixpkgs-index/pointer/aarch64-linux/<rev>
https://raw.githubusercontent.com/Era-Nova/oronix-channel-nixpkgs-index/pointer/aarch64-linux/latest
```

`<rev>` is the full nixpkgs commit; the 30 most recently indexed revisions are kept, and a
missing file means the revision has no index. `latest` follows the head of `nixos-unstable`.
CI writes a pointer only after fetching the root back with only the channel key trusted. The
pointer is not signed; the client trusts the root only through its signature.

## Layout of the channel root

```
channel.json     { schemaVersion, channel, seq, system }; seq is the commit time of the revision
nixpkgs.json     { branch, rev, narHash, glibc }
index.tsv.gz     attribute, package name, version, description, store path; one line per attribute
```

The store path is the first output in `meta.outputsToInstall`. The index depends only on the
revision: a path that Hydra has not built yet is listed too, and the client checks its narinfo on
cache.nixos.org before installing. A wrong line cannot install anything unsigned: the path
still has to come from cache.nixos.org with its signature, and anyone can evaluate the revision
and compare.

The root is input-addressed, so a client accepts it only with the channel signature. It has no
references: the index is compressed so the paths it lists are not scanned as references.
