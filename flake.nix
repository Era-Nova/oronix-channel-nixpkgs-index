{
  description = "Oronix nixpkgs index channel";

  # Only provides the tools that assemble the channel root; the indexed nixpkgs revision is an argument.
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/39b5f66b5e5b20ccd09f8bb68dfb44126068fe94";

  outputs =
    { nixpkgs, ... }:
    let
      system = "aarch64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
    in
    {
      lib.${system}.mkRoot =
        {
          branch,
          rev,
          narHash,
          lastModified,
          glibc,
          index,
        }:
        # runCommand keeps the channel root input-addressed, so clients accept it only with the channel signature.
        pkgs.runCommand "oronix-channel-nixpkgs-index-${builtins.substring 0 12 rev}"
          {
            channelJson = builtins.toJSON {
              schemaVersion = 1;
              channel = "nixpkgs-index";
              seq = lastModified;
              inherit system;
            };
            nixpkgsJson = builtins.toJSON {
              inherit
                branch
                rev
                narHash
                glibc
                ;
            };
            passAsFile = [
              "channelJson"
              "nixpkgsJson"
            ];
          }
          ''
            mkdir -p "$out"
            cp "$channelJsonPath" "$out/channel.json"
            cp "$nixpkgsJsonPath" "$out/nixpkgs.json"
            # Compressed so the store paths it lists never become references of the root.
            gzip -9n < ${index} > "$out/index.tsv.gz"
          '';

      packages.${system}.nix-eval-jobs = pkgs.nix-eval-jobs;
    };
}
