"""
Tests for task and purchase order API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_in_memory_state():
    """Restore the module-level in-memory stores after each test.

    Both endpoints append to lists that live for the whole process, so without
    this a PO or task created in one test would leak into the next.
    """
    saved_pos = list(main.purchase_orders)
    saved_tasks = list(main.tasks)
    yield
    main.purchase_orders[:] = saved_pos
    main.tasks[:] = saved_tasks


@pytest.fixture
def po_payload():
    """Valid purchase order request for backlog item 1."""
    return {
        "backlog_item_id": "1",
        "supplier_name": "Acme Supply",
        "quantity": 350,
        "unit_cost": 12.5,
        "expected_delivery_date": "2026-01-15",
        "notes": "Rush order",
    }


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def test_create_purchase_order(self, client, po_payload):
        """Test creating a purchase order returns the stored PO."""
        response = client.post("/api/purchase-orders", json=po_payload)
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["status"] == "pending"
        assert "-" in po["created_date"]
        for field, value in po_payload.items():
            assert po[field] == value

    def test_get_purchase_order_by_backlog_item(self, client, po_payload):
        """Test fetching the PO created for a backlog item."""
        created = client.post("/api/purchase-orders", json=po_payload).json()

        response = client.get("/api/purchase-orders/1")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_backlog_reflects_purchase_order(self, client, po_payload):
        """Test that backlog items show has_purchase_order after a PO is created."""
        client.post("/api/purchase-orders", json=po_payload)

        backlog = client.get("/api/backlog").json()
        item = next(b for b in backlog if b["id"] == "1")
        assert item["has_purchase_order"] is True

    def test_get_nonexistent_purchase_order(self, client):
        """Test getting a PO for a backlog item that has none."""
        response = client.get("/api/purchase-orders/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client, po_payload):
        """Test creating a PO for a backlog item that doesn't exist."""
        po_payload["backlog_item_id"] = "nonexistent-999"
        response = client.post("/api/purchase-orders", json=po_payload)
        assert response.status_code == 404

    def test_create_purchase_order_invalid_quantity(self, client, po_payload):
        """Test that a non-positive quantity is rejected."""
        po_payload["quantity"] = 0
        response = client.post("/api/purchase-orders", json=po_payload)
        assert response.status_code == 400

    def test_create_purchase_order_missing_field(self, client, po_payload):
        """Test that a missing required field fails validation."""
        del po_payload["supplier_name"]
        response = client.post("/api/purchase-orders", json=po_payload)
        assert response.status_code == 422


class TestTaskEndpoints:
    """Test suite for task endpoints."""

    def test_get_all_tasks(self, client):
        """Test getting tasks returns a list."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_task(self, client):
        """Test creating a task."""
        response = client.post(
            "/api/tasks",
            json={"title": "Reorder sensors", "priority": "high", "dueDate": "2026-12-20"},
        )
        assert response.status_code == 201

        task = response.json()
        assert task["id"].startswith("task-")
        assert task["title"] == "Reorder sensors"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2026-12-20"
        assert task["status"] == "pending"

    def test_new_tasks_listed_first(self, client):
        """Test that the newest task is returned first."""
        client.post("/api/tasks", json={"title": "First", "dueDate": "2026-12-20"})
        client.post("/api/tasks", json={"title": "Second", "dueDate": "2026-12-21"})

        titles = [t["title"] for t in client.get("/api/tasks").json()]
        assert titles[:2] == ["Second", "First"]

    def test_create_task_default_priority(self, client):
        """Test that priority defaults to medium."""
        task = client.post("/api/tasks", json={"title": "Audit", "dueDate": "2026-12-20"}).json()
        assert task["priority"] == "medium"

    def test_create_task_blank_title(self, client):
        """Test that a blank title is rejected."""
        response = client.post("/api/tasks", json={"title": "   ", "dueDate": "2026-12-20"})
        assert response.status_code == 400

    def test_toggle_task(self, client):
        """Test toggling a task between pending and completed."""
        task = client.post("/api/tasks", json={"title": "Audit", "dueDate": "2026-12-20"}).json()

        toggled = client.patch(f"/api/tasks/{task['id']}").json()
        assert toggled["status"] == "completed"

        toggled_back = client.patch(f"/api/tasks/{task['id']}").json()
        assert toggled_back["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task removes it from the list."""
        task = client.post("/api/tasks", json={"title": "Audit", "dueDate": "2026-12-20"}).json()

        response = client.delete(f"/api/tasks/{task['id']}")
        assert response.status_code == 200

        ids = [t["id"] for t in client.get("/api/tasks").json()]
        assert task["id"] not in ids

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/nonexistent-999")
        assert response.status_code == 404
