# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  nix.settings = {
    experimental-features = [
      "blake3-hashes"
      "ca-derivations"
      "dynamic-derivations"
      "git-hashing"
      "impure-derivations"
      "parse-toml-timestamps"
      "pipe-operators"
      "recursive-nix"
    ];
    system-features = [
      "ca-derivations"
      "recursive-nix"
    ];
  };
}
