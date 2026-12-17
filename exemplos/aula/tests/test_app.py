from http import HTTPStatus


def test_home(client):
    # A - Arrange
    response = client.get('/')  # A - Act
    assert response.status_code == HTTPStatus.OK  # A - Assert
    assert response.json() == {'mensagem': 'Hello, World!!!!'}
