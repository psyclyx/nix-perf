# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ pkgs, lib }:
let
  connectTapToBridge =
    network:
    pkgs.writeShellScript "connect-tap-to-bridge-${network}" ''
      export PATH=${pkgs.iproute2}/bin
      ip link add bridge${network} type bridge mcast_snooping 0 2>/dev/null
      ip link set bridge${network} up &&
        ip link set "$1" master bridge${network} up
    '';

  useKernelBridge =
    option:
    let
      driverNetwork = builtins.match ''-netdev vde,id=([^,]+),sock="[$]QEMU_VDE_SOCKET_([0-9]+)"'' option;
      identifier = lib.elemAt driverNetwork 0;
      network = lib.elemAt driverNetwork 1;
    in
    if driverNetwork == null then
      lib.throwIf (lib.hasInfix "QEMU_VDE_SOCKET" option)
        "QEMU's network option has an unknown format: ${option}"
        option
    else
      "-netdev tap,id=${identifier},script=${connectTapToBridge network},downscript=no";
in
{
  virtualMachineModule = {
    # The test driver sends every packet to all machines through one program, which can use only one CPU core.
    options.virtualisation.qemu.options = lib.mkOption { apply = map useKernelBridge; };
  };

  startInOwnNetwork =
    driver:
    pkgs.writeShellScriptBin "start-virtual-machines" ''
      exec ${pkgs.util-linux}/bin/unshare --user --map-current-user --net --keep-caps ${lib.getExe driver} "$@"
    '';
}
