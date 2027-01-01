from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
import pytest
from app.main import app, session_histories
from app.services.auth_service import get_auth_service, AuthService
from app.services.agent_service import execute_action, process_user_message


@pytest.mark.asyncio
async def test_purchase_and_history_tools_never_touch_storage():
    with patch("app.services.inventory_service.update_stock") as change, \
         patch("app.services.inventory_service.record_transaction") as record, \
         patch("app.services.inventory_service.get_transaction_history") as history:
        for qty in (-1, 1, 1000):
            assert not (await execute_action("process_purchase", {"item_name":"Aviator", "quantity":qty}))["success"]
        assert not (await execute_action("get_history", {"customer_name":"Alice"}))["success"]
        change.assert_not_called()
        record.assert_not_called()
        history.assert_not_called()


@pytest.mark.asyncio
async def test_model_cannot_authorize_order_or_invent_completion():
    def reply(text):
        return {"choices":[{"message":{"content":text}}]}
    with patch("app.services.agent_service.get_inventory", return_value=[]), \
         patch("app.services.agent_service.call_llm", new_callable=AsyncMock) as llm:
        llm.side_effect = [
            reply('{"intent":"PURCHASE"}'),
            reply('{"actions":[{"action":"process_purchase","params":{"quantity":1,"item_name":"Aviator"}}]}'),
        ]
        response, intent = await process_user_message("Buy Aviator", [])
        assert intent == "PURCHASE"
        assert "No order was placed" in response
        assert llm.await_count == 2


@pytest.mark.asyncio
async def test_synthetic_catalog_and_blank_query():
    with patch("app.services.agent_service.get_inventory",return_value=[{"name":"Aviator","stock":5,"price":80}]):
        assert not (await execute_action("check_stock", {"item_name":""}))["success"]
        result=await execute_action("check_stock", {"item_name":"Aviator"})
        assert result["data"]["stock"]==5


def test_guest_and_other_user_cannot_reuse_authenticated_chat_history():
    auth = AuthService()
    session_histories.clear()
    one = auth.create_session(auth.create_user("One","one@example.invalid","password"))
    two = auth.create_session(auth.create_user("Two","two@example.invalid","password"))
    app.dependency_overrides[get_auth_service] = lambda: auth
    seen = []
    async def fake_model(message, history):
        seen.append([record.copy() for record in history])
        return "fixture response", "OTHER"
    def body(message):
        return {"session_id":"shared-id","message":message}
    try:
        with patch("app.main.process_user_message",new=fake_model), TestClient(app) as client:
            assert client.post("/chat",json=body("one"),headers={"Authorization":f"Bearer {one}"}).status_code == 200
            assert client.post("/chat",json=body("two"),headers={"Authorization":f"Bearer {two}"}).status_code == 200
            assert client.post("/chat",json=body("guest")).status_code == 200
            assert client.post("/chat",json=body("one again"),headers={"Authorization":f"Bearer {one}"}).status_code == 200
            assert client.post("/chat",json=body("invalid"),headers={"Authorization":"Bearer bad"}).status_code == 401
        assert seen[:3] == [[],[],[]]
        assert seen[3][0]["content"] == "one"
    finally:
        app.dependency_overrides.clear()
        session_histories.clear()
