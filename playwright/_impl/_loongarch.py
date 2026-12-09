# Copyright (c) Microsoft Corporation.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Python only: support for Linux on loongarch64.

Upstream Playwright has no loongarch64 browser builds and no loongarch64 Node.js
binary in the wheel. This module keeps the Python client usable there: it uses
the system Node.js, finds Firefox and Chromium on PATH, and skips the browser
and dependency downloads that can not work on this architecture. The skip is
also in the CLI passed to callers that run the driver directly. Firefox uses
the WebDriver BiDi channel because a system Firefox has no Juggler protocol.

Set PLAYWRIGHT_LOONGARCH_ALLOW_INSTALL=1 to let install commands run anyway.
"""

import os
import platform
import shutil
import sys
from typing import Dict, Optional, Tuple

from playwright._impl.errors import Error

_LOONGARCH_MACHINES = frozenset({"loongarch64", "loong64"})

# Python: only these two browsers have loongarch64 builds from distribution
# packages. The first command of each group is the preferred one.
_BROWSER_COMMANDS: Dict[str, Tuple[str, ...]] = {
    "chromium": ("chromium", "chromium-browser"),
    "firefox": ("firefox",),
}


def is_loongarch64() -> bool:
    """Return True if Python runs on Linux for a loongarch64 CPU."""
    # Python: upstream does not have loongarch64 browser or Node.js builds.
    return sys.platform == "linux" and platform.machine().lower() in _LOONGARCH_MACHINES


def browser_executable_from_path(browser_name: str) -> Optional[str]:
    """Return the first executable of a browser found on PATH, or None."""
    # Python: use the system browser instead of the Playwright browser cache.
    for command in _BROWSER_COMMANDS.get(browser_name, ()):
        executable = shutil.which(command)
        if executable:
            return executable
    return None


def node_executable_from_path() -> Optional[str]:
    """Return the Node.js executable found on PATH, or None."""
    # Python: the loongarch64 wheel does not bundle Node.js.
    return shutil.which("node")


def should_skip_install() -> bool:
    """Return True when install commands must do nothing on this host."""
    # Python: downloads have no loongarch64 build; an explicit opt-in is possible.
    return is_loongarch64() and os.getenv("PLAYWRIGHT_LOONGARCH_ALLOW_INSTALL") != "1"


def launch_channel(browser_name: str, channel: Optional[str]) -> Optional[str]:
    """Return the launch channel to use for a browser on loongarch64.

    A Firefox from a distribution has no Juggler protocol. The moz-firefox
    channel uses WebDriver BiDi, which a current system Firefox supports.
    """
    # Python: a channel set by the caller always keeps its upstream meaning.
    if channel or not is_loongarch64() or browser_name != "firefox":
        return channel
    return "moz-firefox"


def launch_executable_path(
    browser_name: str,
    executable_path: Optional[str],
    channel: Optional[str],
) -> Optional[str]:
    """Return the executable path to send to the driver for a launch.

    An explicit path and a channel keep their upstream meaning. On loongarch64,
    a browser with no explicit path is looked up on PATH.
    """
    # Python: upstream has no executablePath for loongarch64 in its registry.
    if executable_path or channel or not is_loongarch64():
        return executable_path
    executable = browser_executable_from_path(browser_name)
    if not executable:
        raise Error(
            f"Cannot find {browser_name} on PATH on loongarch64. "
            "Install the browser system-wide or pass executable_path to launch()."
        )
    return executable
