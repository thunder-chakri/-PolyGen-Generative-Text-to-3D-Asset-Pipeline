"""Integration tests for glTF/OBJ export and FastAPI REST + WebSocket endpoints."""

from fastapi.testclient import TestClient
import trimesh

from backend.config import OUTPUT_DIR
from backend.main import app


client = TestClient(app)


def test_health_and_presets_endpoints() -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    p = client.get("/api/presets")
    assert p.status_code == 200
    assert len(p.json()["presets"]) >= 5


def test_generate_rest_and_reload_glb() -> None:
    resp = client.post(
        "/api/generate",
        json={
            "prompt": "A rusted, medieval broadsword with a glowing blue sapphire in the hilt",
            "target_polycount": 2200,
            "texture_resolution": 256,
            "style": "medieval",
            "seed": 123,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    job_id = data["job_id"]
    assert data["status"] == "completed"
    assert data["qem_report"]["decimated_faces"] < data["qem_report"]["raw_faces"]

    # Download .glb and verify it parses as a valid glTF 2.0 Scene
    glb_resp = client.get(data["artifacts"]["glb"])
    assert glb_resp.status_code == 200
    assert glb_resp.content[:4] == b"glTF"

    glb_path = OUTPUT_DIR / job_id / "model.glb"
    loaded = trimesh.load(glb_path)
    assert loaded is not None

    # Download .obj
    obj_resp = client.get(data["artifacts"]["obj"])
    assert obj_resp.status_code == 200
    assert "v " in obj_resp.text and "vt " in obj_resp.text


def test_websocket_streaming_pipeline() -> None:
    stages_seen: list[str] = []
    final_result = None

    with client.websocket_connect("/ws/generate") as ws:
        ws.send_json(
            {
                "prompt": "A futuristic stealth drone with glowing cyan sensor",
                "target_polycount": 2000,
                "texture_resolution": 256,
                "style": "sci_fi",
                "seed": 99,
            }
        )
        while True:
            msg = ws.receive_json()
            if msg["type"] == "stage":
                stages_seen.append(msg["data"]["stage"])
            elif msg["type"] == "result":
                final_result = msg["data"]
                break
            elif msg["type"] == "error":
                raise AssertionError(msg["message"])

    assert final_result is not None
    assert final_result["blueprint"]["archetype"] == "drone"
    assert "qem_decimation" in stages_seen
    assert "glb_export" in stages_seen
