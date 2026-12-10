from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_csv_upload_status_and_delete():
    csv_content = (
        b"Date,Description,Debit,Credit\n"
        b"2026-11-01,ACME Salary,,85000\n"
        b"2026-11-02,Zomato,1250,\n"
    )

    upload = client.post("/api/uploads", files={"file": ("statement.csv", csv_content, "text/csv")})

    assert upload.status_code == 201
    body = upload.json()
    upload_id = body["upload_id"]
    assert body["valid_row_count"] == 2

    status_response = client.get(f"/api/uploads/{upload_id}/status")
    assert status_response.status_code == 200

    transactions_response = client.get(f"/api/uploads/{upload_id}/transactions")
    assert transactions_response.status_code == 200
    transactions = transactions_response.json()["transactions"]
    assert len(transactions) == 2

    delete_response = client.delete(f"/api/uploads/{upload_id}")
    assert delete_response.status_code == 204
    assert client.get(f"/api/uploads/{upload_id}/status").status_code == 404


def test_pdf_upload_is_explicitly_unsupported_in_phase1():
    response = client.post("/api/uploads", files={"file": ("statement.pdf", b"%PDF-1.4", "application/pdf")})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "unsupported_format"


def test_empty_upload_is_rejected():
    response = client.post("/api/uploads", files={"file": ("statement.csv", b"", "text/csv")})

    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "invalid_file"
