# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ pkgs, ... }:
{
  version = pkgs.nix-eval-jobs.version;
  actions = ./actions.py;
  machines.client.environment.systemPackages = [ pkgs.nix-eval-jobs ];
}
