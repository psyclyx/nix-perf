# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{
  outputs =
    _:
    let
      selected = builtins.fromJSON (builtins.readFile ./benchmark.json);
      size = builtins.fromJSON (builtins.readFile ./result_size.json);
      programs = builtins.appendContext size.programs { ${size.programs}.path = true; };

      saveFiles =
        {
          deleted-file = "cat > $out/file && rm $out/file";
          large-file = "cat > $out/file";
          small-files = "split --bytes=${toString size.smallFileBytes} --suffix-length=4 - $out/file-";
        }
        .${selected.repository_name};
    in
    {
      hydraJobs.job = derivation {
        name = "random-files";
        inherit (selected) system;
        salt = selected.input;
        builder = "/bin/sh";
        args = [
          "-c"
          ''
            export PATH=${programs}/bin
            mkdir $out
            openssl enc -aes-256-ctr -nosalt -pbkdf2 -pass "pass:$salt" < /dev/zero 2> /dev/null \
              | base64 --wrap=0 | head --bytes=${toString size.totalBytes} | (${saveFiles})
          ''
        ];
      };
    };
}
