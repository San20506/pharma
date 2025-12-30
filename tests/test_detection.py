"""
Pharma AI - Detection Tests
"""
import pytest
import io
from httpx import AsyncClient, ASGITransport
from src.api.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    """Async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def mock_image():
    """Create a mock image file."""
    # Create a minimal valid JPEG
    jpeg_bytes = bytes([
        0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46, 0x00,
        0x01, 0x01, 0x00, 0x00, 0x01, 0x00, 0x01, 0x00, 0x00, 0xFF, 0xDB,
        0x00, 0x43, 0x00, 0x08, 0x06, 0x06, 0x07, 0x06, 0x05, 0x08, 0x07,
        0xFF, 0xD9
    ])
    return jpeg_bytes


@pytest.mark.anyio
async def test_classify_no_image(client):
    """Test classify endpoint without image."""
    response = await client.post("/api/v1/detection/classify")
    assert response.status_code == 422


@pytest.mark.anyio
async def test_classify_with_image(client, mock_image):
    """Test classify endpoint with image."""
    files = {"image": ("test.jpg", io.BytesIO(mock_image), "image/jpeg")}
    response = await client.post("/api/v1/detection/classify", files=files)
    assert response.status_code == 200
    data = response.json()
    assert "classification" in data
    assert "confidence" in data
    assert data["classification"] in ["authentic", "counterfeit", "damaged", "unknown"]


@pytest.mark.anyio
async def test_classify_invalid_file_type(client):
    """Test classify with invalid file type."""
    files = {"image": ("test.txt", io.BytesIO(b"not an image"), "text/plain")}
    response = await client.post("/api/v1/detection/classify", files=files)
    assert response.status_code == 400


@pytest.mark.anyio
async def test_batch_classify(client):
    """Test batch classification endpoint."""
    response = await client.post(
        "/api/v1/detection/batch",
        json={"images": [{"url": "http://example.com/img1.jpg"}]},
    )
    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "queued"


@pytest.mark.anyio
async def test_batch_classify_too_many(client):
    """Test batch with too many images."""
    images = [{"url": f"http://example.com/img{i}.jpg"} for i in range(101)]
    response = await client.post("/api/v1/detection/batch", json={"images": images})
    assert response.status_code == 400


@pytest.mark.anyio
async def test_detection_stats(client):
    """Test detection stats endpoint."""
    response = await client.get("/api/v1/detection/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_processed" in data
    assert "authentic" in data
    assert "counterfeit" in data


@pytest.mark.anyio
async def test_list_detection_results(client):
    """Test listing detection results."""
    response = await client.get("/api/v1/detection/results")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
