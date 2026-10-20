"""Authentication regression tests. Fake credentials; no network access."""
import json
from unittest.mock import mock_open, patch

import pytest
import requests

from clay_client import ClayClient
from clay_flow import FlowClient
from clay_workspace_costs import ReadOnlyClayClient
from rex_mcp import PluginClient


def assert_authenticated_request(client, value):
    request = client.session.prepare_request(
        requests.Request("GET", "https://api.clay.com/v3/me")
    )
    assert request.headers["Cookie"] == f"__Host-claysession={value}"
    for url in ("http://api.clay.com/v3/me", "https://example.com/",
                "https://app.clay.com/"):
        request = client.session.prepare_request(requests.Request("GET", url))
        assert "Cookie" not in request.headers


@pytest.mark.parametrize("cls", [ClayClient, FlowClient, ReadOnlyClayClient])
def test_existing_session_file_uses_new_wire_name(cls, monkeypatch):
    monkeypatch.delenv("CLAY_SESSION", raising=False)
    client = cls.__new__(cls)
    client.session = requests.Session()
    with patch("builtins.open", mock_open(
        read_data=json.dumps({"claysession": "fake-file-session"})
    )):
        client._load_cookies()
    assert_authenticated_request(client, "fake-file-session")


@pytest.mark.parametrize("cls", [FlowClient, ReadOnlyClayClient, PluginClient])
def test_environment_session_takes_precedence(cls, monkeypatch):
    monkeypatch.setenv("CLAY_SESSION", "  fake-env-session  ")
    monkeypatch.setattr("rex_mcp.settings", lambda: {"allowedWorkspaceIds": [1]})
    client = cls.__new__(cls)
    client.session = requests.Session()
    with patch("builtins.open", side_effect=AssertionError("Must not read a file")):
        client._load_cookies()
    assert_authenticated_request(client, "fake-env-session")


def test_plugin_reads_existing_configured_session_file(monkeypatch, tmp_path):
    monkeypatch.delenv("CLAY_SESSION", raising=False)
    source = tmp_path / "clay-session.json"
    source.write_text(json.dumps({"claysession": "fake-plugin-session"}))
    monkeypatch.setattr("rex_mcp.settings", lambda: {"sessionFile": str(source)})
    client = PluginClient.__new__(PluginClient)
    client.session = requests.Session()
    client._load_cookies()
    assert_authenticated_request(client, "fake-plugin-session")
