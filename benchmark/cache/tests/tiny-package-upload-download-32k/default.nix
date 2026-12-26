# SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
# SPDX-License-Identifier: MIT

arguments:
import ../tiny-package-upload-download (arguments // { packageCount = 32000; })
// {
  name = "Tiny Package Upload and Download Test (32,000 packages)";
  description = "16 clients upload 32,000 random packages of 3 KB to a binary cache and request random packages from it. They first only upload, then only request packages, then do both at the same time.";
  timeoutSeconds = 1200;
  expectedMeasurementMinutes = 3;
}
