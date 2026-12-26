# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

arguments:
import ../dispatch-mirror (arguments // { packageCount = 1; })
// {
  name = "Dispatch Mirror Test (1 package)";
  description = "Build the Linux kernel with a fresh salt, so it compiles for real.";
  timeoutSeconds = 7200;
  expectedMeasurementMinutes = 45;
}
