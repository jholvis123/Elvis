"""Bandeja de contacto del admin: listar, ver y eliminar."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.infrastructure.persistence.models import ContactModel


def _crear_mensaje(db: Session) -> str:
    contact = ContactModel(
        name="Ana Prueba",
        email="ana@example.com",
        project_type="web",
        message="Mensaje de prueba para la bandeja",
        status="pending",
    )
    db.add(contact)
    db.commit()
    return str(contact.id)


def test_admin_lista_ve_y_elimina(client: TestClient, db: Session, admin_headers: dict):
    contact_id = _crear_mensaje(db)

    listado = client.get("/api/v1/contact?skip=0&limit=10", headers=admin_headers)
    assert listado.status_code == 200
    assert listado.json()["total"] == 1
    assert listado.json()["items"][0]["name"] == "Ana Prueba"

    assert client.get(f"/api/v1/contact/{contact_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/v1/contact/{contact_id}", headers=admin_headers).status_code in (200, 204)
    assert client.get("/api/v1/contact", headers=admin_headers).json()["total"] == 0


def test_bandeja_requiere_sesion(client: TestClient):
    assert client.get("/api/v1/contact").status_code == 401
