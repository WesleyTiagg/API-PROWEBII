from http import HTTPStatus

from freezegun import freeze_time


def test_obter_token(client, usuario):
    response = client.post(
        '/auth/token',
        data={'username': usuario.email, 'password': usuario.senha_em_texto},
    )

    token = response.json()

    assert response.status_code == HTTPStatus.OK
    assert token['token_type'] == 'Bearer'
    assert 'access_token' in token


def test_senha_errada(client, usuario):
    response = client.post(
        '/auth/token',
        data={'username': usuario.email, 'password': 'senha-errada'},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'Usuário ou senha incorreta!'}


def test_email_inexistente(client, usuario):
    response = client.post(
        '/auth/token',
        data={
            'username': 'email-inexistente@example.com',
            'password': usuario.senha_em_texto,
        },
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'Usuário ou senha incorreta!'}


def test_refresh_token(client, token):
    response = client.post(
        '/auth/refresh_token',
        headers={'Authorization': f'Bearer {token}'},
    )

    assert response.status_code == HTTPStatus.OK
    assert 'access_token' in response.json()
    assert response.json()['token_type'] == 'Bearer'


def test_token_expira_em_30_minutos(client, usuario):
    with freeze_time('2026-12-03 12:00:00'):
        response = client.post(
            '/auth/token',
            data={
                'username': usuario.email,
                'password': usuario.senha_em_texto,
            },
        )
        assert response.status_code == HTTPStatus.OK
        token = response.json()['access_token']

    with freeze_time('2026-12-03 12:31:00'):
        response = client.delete(
            f'/usuarios/{usuario.id}',
            headers={'Authorization': f'Bearer {token}'},
        )
        assert response.status_code == HTTPStatus.UNAUTHORIZED
        assert response.json() == {
            'detail': 'Não pode validar as credenciais!'
        }


def test_refresh_token_expirado_em_30_minutos(client, usuario):
    with freeze_time('2026-12-03 12:00:00'):
        response = client.post(
            '/auth/token',
            data={
                'username': usuario.email,
                'password': usuario.senha_em_texto,
            },
        )
        assert response.status_code == HTTPStatus.OK
        token = response.json()['access_token']

    with freeze_time('2026-12-03 12:31:00'):
        response = client.post(
            '/auth/refresh_token',
            headers={'Authorization': f'Bearer {token}'},
        )
        assert response.status_code == HTTPStatus.UNAUTHORIZED
        assert response.json() == {
            'detail': 'Não pode validar as credenciais!'
        }
