from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def post(csv: bytes, risk_level="0.15", max_weight="0.3"):
    return client.post(
        "/optimize-portfolio",
        files={"file": ("returns.csv", csv, "text/csv")},
        data={"risk_level": risk_level, "max_weight": max_weight},
    )


def test_happy_path(returns_csv):
    r = post(returns_csv)
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"optimal_portfolio"}
    assert abs(sum(body["optimal_portfolio"].values()) - 1) < 1e-4


def test_infeasible_risk_returns_422_with_floor(returns_csv):
    r = post(returns_csv, risk_level="0.0001")
    assert r.status_code == 422
    assert "min_risk_level" in r.json()["detail"]


def test_bad_params_return_422(returns_csv):
    assert post(returns_csv, max_weight="1.5").status_code == 422
    assert post(returns_csv, risk_level="-1").status_code == 422
    assert post(b"not,a\ncsv").status_code == 422


def test_health():
    assert client.get("/health").json() == {"status": "ok"}
