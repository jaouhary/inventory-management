"""
Tests for report API endpoints (quarterly and monthly trends).
"""
import pytest


class TestQuarterlyReportEndpoints:
    """Test suite for /api/reports/quarterly."""

    def test_get_quarterly_reports(self, client):
        """Test getting all quarterly reports."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert [q["quarter"] for q in data] == ["Q1-2025", "Q2-2025", "Q3-2025", "Q4-2025"]
        for q in data:
            for field in ["total_orders", "total_revenue", "delivered_orders",
                          "avg_order_value", "fulfillment_rate"]:
                assert field in q

    def test_quarterly_totals_match_orders(self, client):
        """Test that quarterly order counts and revenue add up to all orders."""
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/quarterly").json()

        assert sum(q["total_orders"] for q in data) == len(orders)
        expected_revenue = sum(o["total_value"] for o in orders)
        assert abs(sum(q["total_revenue"] for q in data) - expected_revenue) < 0.05

    def test_quarterly_calculations(self, client):
        """Test average order value and fulfillment rate per quarter."""
        for q in client.get("/api/reports/quarterly").json():
            assert abs(q["avg_order_value"] - q["total_revenue"] / q["total_orders"]) < 0.01
            expected_rate = q["delivered_orders"] / q["total_orders"] * 100
            assert abs(q["fulfillment_rate"] - expected_rate) < 0.1

    def test_get_quarterly_reports_by_warehouse(self, client):
        """Test filtering quarterly reports by warehouse."""
        tokyo_orders = client.get("/api/orders?warehouse=Tokyo").json()
        data = client.get("/api/reports/quarterly?warehouse=Tokyo").json()
        assert sum(q["total_orders"] for q in data) == len(tokyo_orders)

    def test_get_quarterly_reports_by_quarter(self, client):
        """Test that a quarter filter returns only that quarter."""
        data = client.get("/api/reports/quarterly?month=Q2-2025").json()
        assert [q["quarter"] for q in data] == ["Q2-2025"]

    def test_get_quarterly_reports_multiple_filters(self, client):
        """Test combined filters match the orders endpoint."""
        query = "warehouse=London&category=Sensors&status=Delivered&month=Q3-2025"
        orders = client.get(f"/api/orders?{query}").json()
        data = client.get(f"/api/reports/quarterly?{query}").json()

        assert sum(q["total_orders"] for q in data) == len(orders)
        # Filtering on Delivered means every remaining order is delivered
        for q in data:
            assert q["fulfillment_rate"] == 100.0

    def test_get_quarterly_reports_no_matches(self, client):
        """Test that filters matching nothing return an empty list."""
        response = client.get("/api/reports/quarterly?warehouse=Nowhere")
        assert response.status_code == 200
        assert response.json() == []


class TestMonthlyTrendEndpoints:
    """Test suite for /api/reports/monthly-trends."""

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends for all months, sorted."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        months = [m["month"] for m in data]
        assert len(months) == 12
        assert months == sorted(months)
        for m in data:
            assert "order_count" in m
            assert "delivered_count" in m
            assert m["delivered_count"] <= m["order_count"]

    def test_monthly_revenue_is_rounded(self, client):
        """Test revenue has no floating point noise beyond cents."""
        for m in client.get("/api/reports/monthly-trends").json():
            assert round(m["revenue"], 2) == m["revenue"]

    def test_get_monthly_trends_by_month(self, client):
        """Test that a month filter returns only that month."""
        data = client.get("/api/reports/monthly-trends?month=2025-03").json()
        assert [m["month"] for m in data] == ["2025-03"]

    def test_get_monthly_trends_by_category(self, client):
        """Test filtering monthly trends by category matches orders."""
        orders = client.get("/api/orders?category=Sensors").json()
        data = client.get("/api/reports/monthly-trends?category=Sensors").json()
        assert sum(m["order_count"] for m in data) == len(orders)

    def test_monthly_and_quarterly_agree(self, client):
        """Test monthly order counts sum to the quarterly counts."""
        quarterly = client.get("/api/reports/quarterly?warehouse=San Francisco").json()
        monthly = client.get("/api/reports/monthly-trends?warehouse=San Francisco").json()
        assert sum(m["order_count"] for m in monthly) == sum(q["total_orders"] for q in quarterly)
