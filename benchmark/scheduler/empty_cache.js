// SPDX-FileCopyrightText: 2026 Wavelens GmbH <info@wavelens.io>
// SPDX-License-Identifier: MIT

import crypto from 'crypto';

function pathDelayMilliseconds(path) {
    const share = crypto.createHash('sha256').update(path).digest().readUInt32BE(0) / 2 ** 32;
    return share < 0.01 ? 1000 : 20 + 61 * share;
}

function respondNotFoundAfterPathDelay(request) {
    setTimeout(() => request.return(404), pathDelayMilliseconds(request.uri));
}

export default { respondNotFoundAfterPathDelay };
