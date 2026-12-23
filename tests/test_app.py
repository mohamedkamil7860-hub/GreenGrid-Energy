import sys
from pathlib import Path
 
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "app")
)
 
from app import app
 
 
def test_health():
    client = app.test_client()
    response = client.get("/health")
 
    assert response.status_code == 200
    assert response.json["status"] == "healthy"
 
 
def test_facilities():
    client = app.test_client()
    response = client.get("/api/facilities")
 
    assert response.status_code == 200
    assert len(response.json) == 3
 
 
def test_total_generation():
    client = app.test_client()
    response = client.get("/api/facilities")
 
    total = sum(
        facility["generation"]
        for facility in response.json
    )
 
    assert total == 690
 
 
def test_failure_detection(monkeypatch):
    monkeypatch.setenv("SIMULATE_FAILURE", "true")
 
  
 