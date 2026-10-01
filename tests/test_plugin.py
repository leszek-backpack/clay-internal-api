"""MCP contract, tenant boundaries and mutation safeguards, with no Clay access."""
import contextlib
import copy
import json
from unittest.mock import Mock

import pytest
import rex_mcp as rex


@pytest.fixture
def fake(monkeypatch):
    c = Mock()
    c.workspace_id = 1
    table = {"id": "t_test", "workbookId": "wb_test", "firstViewId": "gv_test",
             "tableSettings": {"AUTO_RUN_ON": False},
             "views": [{"id": "gv_test"}], "fields": [{"id": "f_test", "name": "Company", "type": "text"}]}
    c.get_table.side_effect = lambda *_: {"table": copy.deepcopy(table)}
    c.get_workbook.return_value = {"id": "wb_test", "workspaceId": 1, "settings": {"isAutoRun": False}}
    c.get_record_ids.return_value = ["r_one", "r_two", "r_three"]
    c.get_records.side_effect = lambda tid, ids: [{"id": x, "cells": {}} for x in ids]
    c.workbook_url.return_value = "https://app.clay.com/workspaces/1/workbooks/wb_test/tables/t_test"
    @contextlib.contextmanager
    def factory(ws):
        assert ws == 1
        yield c
    monkeypatch.setattr(rex, "client", factory)
    monkeypatch.setattr(rex, "settings", lambda: {"allowedWorkspaceIds": [1], "maxRunRows": 2})
    return c


def test_cross_workspace_read_returns_no_table(fake):
    fake.get_workbook.return_value["workspaceId"] = 2
    with pytest.raises(rex.RexError, match="outside"):
        rex.rex_read_table(1, "t_test")


def test_write_refuses_autorun_and_missing_setting(fake):
    table = fake.get_table("t_test")["table"]
    for settings in ({}, {"AUTO_RUN_ON": True}):
        table["tableSettings"] = settings
        fake.get_table.side_effect = lambda *_: {"table": copy.deepcopy(table)}
        with pytest.raises(rex.RexError, match="auto-run"):
            rex.rex_add_rows(1, "t_test", [{"f_test": "Example"}])
    fake.create_records.assert_not_called()


def test_unknown_field_never_writes(fake):
    with pytest.raises(rex.RexError, match="column IDs"):
        rex.rex_add_rows(1, "t_test", [{"f_unknown": "Example"}])
    fake.create_records.assert_not_called()


def test_run_empty_list_fails_protocol_validation(fake):
    # Pydantic validates tool arguments before the underlying function executes.
    import asyncio
    with pytest.raises(Exception, match="at least 1"):
        asyncio.run(rex.mcp.call_tool("rex_run_columns", {"workspace_id": 1, "table_id": "t_test",
                    "column_ids": ["f_test"], "record_ids": []}))
    fake.run_column.assert_not_called()


@pytest.mark.parametrize("ids", [["r_one", "r_two", "r_three"], ["r_one", "r_one"], ["r_elsewhere"]])
def test_invalid_run_never_triggers(fake, ids):
    with pytest.raises(rex.RexError):
        rex.rex_run_columns(1, "t_test", ["f_test"], ids)
    fake.run_column.assert_not_called()


def test_selected_run_is_only_started(fake):
    out = rex.rex_run_columns(1, "t_test", ["f_test"], ["r_one"])
    fake.run_column.assert_called_once_with("t_test", ["f_test"], record_ids=["r_one"])
    assert out["status"] == "started"


def test_record_pagination_and_view_boundary(fake):
    out = rex.rex_read_rows(1, "t_test", limit=1, offset=1).structuredContent
    assert [r["id"] for r in out["rows"]] == ["r_two"]
    assert out["totalRows"] == 3 and out["nextOffset"] == 2
    with pytest.raises(rex.RexError, match="View"):
        rex.rex_read_rows(1, "t_test", view_id="gv_other")


def test_accounts_are_allowlisted(fake):
    fake.list_auth_accounts.return_value = [{"id": "aa_one", "name": "AI", "token": "SECRET", "settings": {"apiKey": "SECRET"}}]
    assert rex.rex_list_accounts(1) == {"accounts": [{"id": "aa_one", "name": "AI"}]}


def test_reference_cannot_read_files_outside_package():
    with pytest.raises(rex.RexError):
        rex.rex_reference("../../clay-session.json")


def test_workspace_connection_allowlist(monkeypatch, tmp_path):
    p = tmp_path / "plugin.json"
    p.write_text(json.dumps({"allowedWorkspaceIds": [1]}))
    monkeypatch.setattr(rex, "CONFIG", p)
    with pytest.raises(rex.RexError, match="outside this Rex connection"):
        with rex.client(2):
            pytest.fail("Must not construct a Clay client")


@pytest.mark.asyncio
async def test_mcp_schema_annotations_resources():
    tools = {t.name: t for t in await rex.mcp.list_tools()}
    assert len(tools) >= 15
    assert tools["rex_run_columns"].annotations.destructiveHint
    assert tools["rex_run_columns"].annotations.openWorldHint
    assert not tools["rex_create_table"].annotations.readOnlyHint
    for t in tools.values():
        assert t.annotations is not None
        assert not any(k in str(t.inputSchema).lower() for k in ["password", "cookie", "api_key"])
    resources = await rex.mcp.list_resources()
    assert any(str(r.uri) == rex.UI_URI for r in resources)


def test_create_stops_if_clay_ignores_pause(fake):
    table = fake.get_table('t_test')['table']
    table['tableSettings']['AUTO_RUN_ON'] = True
    fake.create_table.return_value = table
    fake.get_table.side_effect = lambda *_: {'table': copy.deepcopy(table)}
    with pytest.raises(rex.RexError, match='auto-run'):
        rex.rex_create_table(1, 'Test')
    fake.delete_records.assert_not_called()


def test_new_table_preserves_nonempty_seed(fake):
    fake.create_table.return_value = fake.get_table('t_test')['table']
    fake.get_record_ids.return_value = ['r_one']
    fake.get_records.side_effect = lambda *_: [{'id': 'r_one', 'cells': {'f_test': {'value': 'Real input'}}}]
    rex.rex_create_table(1, 'Test')
    fake.delete_records.assert_not_called()
