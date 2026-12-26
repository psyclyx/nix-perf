# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ pkgs, ... }:
{
  version = pkgs.nix.version;
  actions = ./actions.py;
}
