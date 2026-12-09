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

"""Python only: tests of the loongarch64 support in this repository."""

import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from playwright._impl import _loongarch
from playwright._impl.errors import Error


@pytest.fixture
def loongarch_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_loongarch, "sys", SimpleNamespace(platform="linux"))
    monkeypatch.setattr(
        _loongarch, "platform", SimpleNamespace(machine=lambda: "loongarch64")
    )


def test_should_detect_loongarch64(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_loongarch, "sys", SimpleNamespace(platform="linux"))
    monkeypatch.setattr(
        _loongarch, "platform", SimpleNamespace(machine=lambda: "LoongArch64")
    )
    assert _loongarch.is_loongarch64()

    monkeypatch.setattr(
        _loongarch, "platform", SimpleNamespace(machine=lambda: "loong64")
    )
    assert _loongarch.is_loongarch64()

    monkeypatch.setattr(
        _loongarch, "platform", SimpleNamespace(machine=lambda: "x86_64")
    )
    assert not _loongarch.is_loongarch64()

    monkeypatch.setattr(_loongarch, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(
        _loongarch, "platform", SimpleNamespace(machine=lambda: "loongarch64")
    )
    assert not _loongarch.is_loongarch64()


def test_should_find_supported_browsers_on_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    commands = {
        "chromium-browser": "/usr/bin/chromium-browser",
        "firefox": "/usr/bin/firefox",
    }
    monkeypatch.setattr(
        _loongarch, "shutil", SimpleNamespace(which=lambda name: commands.get(name))
    )
    assert (
        _loongarch.browser_executable_from_path("chromium")
        == "/usr/bin/chromium-browser"
    )
    assert _loongarch.browser_executable_from_path("firefox") == "/usr/bin/firefox"
    assert _loongarch.browser_executable_from_path("webkit") is None


def test_should_use_browser_from_path_on_loongarch(
    loongarch_host: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        _loongarch,
        "shutil",
        SimpleNamespace(
            which=lambda name: "/opt/bin/chromium" if name == "chromium" else None
        ),
    )
    assert (
        _loongarch.launch_executable_path("chromium", None, None) == "/opt/bin/chromium"
    )


def test_should_use_bidi_channel_for_firefox_on_loongarch(
    loongarch_host: None,
) -> None:
    assert _loongarch.launch_channel("firefox", None) == "moz-firefox"
    assert _loongarch.launch_channel("chromium", None) is None
    assert _loongarch.launch_channel("firefox", "firefox") == "firefox"


def test_should_keep_explicit_path_and_channel_on_loongarch(
    loongarch_host: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        _loongarch, "shutil", SimpleNamespace(which=lambda name: "/opt/bin/firefox")
    )
    assert (
        _loongarch.launch_executable_path("firefox", "/custom/firefox", None)
        == "/custom/firefox"
    )
    assert _loongarch.launch_executable_path("firefox", None, "firefox") is None


def test_should_raise_when_no_browser_is_on_path_on_loongarch(
    loongarch_host: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_loongarch, "shutil", SimpleNamespace(which=lambda name: None))
    with pytest.raises(Error, match="Cannot find firefox on PATH"):
        _loongarch.launch_executable_path("firefox", None, None)


def test_should_keep_upstream_behavior_on_other_hosts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_loongarch, "is_loongarch64", lambda: False)
    monkeypatch.setattr(
        _loongarch, "shutil", SimpleNamespace(which=lambda name: "/opt/bin/chromium")
    )
    assert _loongarch.launch_executable_path("chromium", None, None) is None
    assert _loongarch.launch_channel("firefox", None) is None
    assert not _loongarch.should_skip_install()


def test_should_skip_install_on_loongarch_by_default(
    loongarch_host: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("PLAYWRIGHT_LOONGARCH_ALLOW_INSTALL", raising=False)
    assert _loongarch.should_skip_install()

    monkeypatch.setenv("PLAYWRIGHT_LOONGARCH_ALLOW_INSTALL", "1")
    assert not _loongarch.should_skip_install()


def test_should_use_node_from_path_on_loongarch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from playwright._impl import _driver

    monkeypatch.setattr(_driver, "is_loongarch64", lambda: True)
    monkeypatch.setattr(_driver, "node_executable_from_path", lambda: "/usr/bin/node")
    monkeypatch.delenv("PLAYWRIGHT_NODEJS_PATH", raising=False)
    executable, cli = _driver.compute_driver_executable()
    assert executable == "/usr/bin/node"
    assert cli == str(Path(_driver.__file__).parent / "_loongarch_cli.js")


def test_driver_cli_should_skip_install_directly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from playwright._impl import _driver

    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is not on PATH")
    assert node is not None
    wrapper = Path(_driver.__file__).parent / "_loongarch_cli.js"
    monkeypatch.delenv("PLAYWRIGHT_LOONGARCH_ALLOW_INSTALL", raising=False)
    process = subprocess.run(
        [node, str(wrapper), "install", "--with-deps", "firefox"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert process.returncode == 0
    assert process.stdout == ""
    assert "skipped by default" in process.stderr


def test_cli_should_skip_install_on_loongarch(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import playwright.__main__ as cli

    monkeypatch.setattr(cli, "should_skip_install", lambda: True)
    monkeypatch.setattr(cli.sys, "argv", ["playwright", "install-deps", "chromium"])
    with pytest.raises(SystemExit) as exit_info:
        cli.main()
    assert exit_info.value.code == 0
    assert "skipped by default" in capsys.readouterr().err
