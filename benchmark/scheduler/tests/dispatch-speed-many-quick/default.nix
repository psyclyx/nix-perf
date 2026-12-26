# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

arguments:
import ../dispatch-speed-many (arguments // { depth = 6; })
// {
  name = "Dispatch Speed Many Test (600 packages per flake)";
  description = "Build 32 separate flakes at the same time. Each one has 600 packages that finish immediately, in 6 layers with 100 packages each. The 3 lowest layers are the same in all flakes.";
  timeoutSeconds = 3600;
  expectedMeasurementMinutes = 15;
}
