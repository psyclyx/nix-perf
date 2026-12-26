# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

arguments:
import ../dispatch-mirror (arguments // { packageCount = 8; })
// {
  name = "Dispatch Mirror Test (8 packages)";
  description = "Build the Linux kernel, Firefox, GHC, LLVM, GCC, Rust, Go and Node.js with a fresh salt, so every one of them compiles for real.";
  timeoutSeconds = 28800;
  expectedMeasurementMinutes = 240;
}
