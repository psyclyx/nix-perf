# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

{ pkgs, lib }:
lib.mapAttrs' (name: package: lib.nameValuePair "package-links/${name}" { source = package; }) {
  emacs = pkgs.emacs-nox;
  inherit (pkgs)
    ffmpeg
    firefox
    gimp
    inkscape
    vlc
    ;
}
