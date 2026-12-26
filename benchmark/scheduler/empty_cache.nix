# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ pkgs }:
let
  certificates =
    pkgs.runCommand "empty-cache-certificates" { nativeBuildInputs = [ pkgs.openssl ]; }
      ''
        mkdir $out && cd $out
        new_key="-newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes"
        openssl req -x509 $new_key -days 36500 -subj "/CN=nix-perf" -keyout ca.key -out ca.crt
        openssl req -new $new_key -subj "/CN=client" -keyout client.key -out client.csr
        printf 'subjectAltName=DNS:client\nbasicConstraints=critical,CA:FALSE\n' > client.ext
        openssl x509 -req -days 36500 -in client.csr -CA ca.crt -CAkey ca.key -extfile client.ext -out client.crt
      '';
in
{
  url = "https://client";

  # Gradient requires a key for every cache. The empty cache never signs anything.
  publicKey = "cache.nixos.org-1:6NCHdD59X431o0gWypbMrAURkbJ16ZPMQFGspcDShjY=";

  serverConfiguration.security.pki.certificateFiles = [ "${certificates}/ca.crt" ];

  clientConfiguration = {
    networking.firewall.allowedTCPPorts = [ 443 ];

    services.nginx = {
      enable = true;
      additionalModules = [ pkgs.nginxModules.njs ];
      appendConfig = "worker_rlimit_nofile 65536;";
      eventsConfig = "worker_connections 16384;";
      commonHttpConfig = "js_import empty_cache from ${./empty_cache.js};";
      virtualHosts.client = {
        onlySSL = true;
        sslCertificate = "${certificates}/client.crt";
        sslCertificateKey = "${certificates}/client.key";
        locations = {
          "/".extraConfig = "js_content empty_cache.respondNotFoundAfterPathDelay;";
          "= /nix-cache-info".return = ''200 "StoreDir: /nix/store\nWantMassQuery: 1\nPriority: 40\n"'';
        };
      };
    };
  };
}
