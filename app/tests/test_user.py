import pytest

@pytest.mark.asyncio
async def test_register_user_success(client):
    response = await client.post(
        "/api/v1/users/register",
        json={
            "name": "UniqueSuccessUser",
            "email": "unique_success@example.com",
            "password": "Password123"
        }
    )
    # Зверни увагу: якщо роутер повертає 200, вкажи 200 замість 201
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "unique_success@example.com"

@pytest.mark.asyncio
async def test_register_user_weak_password(client):
    response = await client.post(
        "/api/v1/users/register",
        json={
            "name": "TestUser2",
            "email": "test2@example.com",
            "password": "123"
        }
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    user_data = {
        "name": "TestUser3",
        "email": "duplicate@example.com",
        "password": "Password123"
    }
    # Перша реєстрація
    await client.post("/api/v1/users/register", json=user_data)

    # Повторна реєстрація з тим самим email
    response = await client.post("/api/v1/users/register", json=user_data)
    assert response.status_code == 400
    assert response.json()["detail"] == "Email already registered"