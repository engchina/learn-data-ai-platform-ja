"""Polaris に、決めた名前空間を読むだけの役割と、利用者を作る（grant）、消す（remove）。何度動かしても同じ結果になる"""
import contextlib
import json
import urllib.parse

import kube


@contextlib.contextmanager
def management():
    """Polaris の管理の API を、利用者 root で呼ぶ関数を返す"""
    with kube.forward("polaris", 8181) as url:
        client, secret = kube.secret("polaris-root")["credential"].split(":")
        form = {"grant_type": "client_credentials", "client_id": client, "client_secret": secret, "scope": "PRINCIPAL_ROLE:ALL"}
        bearer = json.loads(kube.http("POST", url + "/api/catalog/v1/oauth/tokens", urllib.parse.urlencode(form).encode())[1])["access_token"]

        def api(method, path, body=None):
            code, raw = kube.http(method, url + "/api/management/v1" + path, json.dumps(body).encode() if body else None,
                                  {"Authorization": "Bearer " + bearer, "Content-Type": "application/json"},
                                  (409,) if body else (404,))      # 409：もうある、404：もうない
            return code, json.loads(raw) if raw else None

        yield api


def grant(user, role, spaces, rights, anywhere=()):
    """利用者 user に、役割 role を付ける。認証情報は、Secret の polaris-<user> に保存する。新しく作ったら True"""
    with management() as api:
        api("POST", "/catalogs/shiosai/catalog-roles", {"catalogRole": {"name": role}})
        for space in spaces:
            for right in rights:
                api("PUT", f"/catalogs/shiosai/catalog-roles/{role}/grants", {"grant": {"type": "namespace", "namespace": [space], "privilege": right}})
        for right in anywhere:                # カタログ全体に付ける権限
            api("PUT", f"/catalogs/shiosai/catalog-roles/{role}/grants", {"grant": {"type": "catalog", "privilege": right}})
        code, made = api("POST", "/principals", {"principal": {"name": user}})
        if code == 201:                        # 認証情報は、作ったときの一度だけ返る
            kube.save_secret(f"polaris-{user}", credential=f"{made['credentials']['clientId']}:{made['credentials']['clientSecret']}")
        api("POST", "/principal-roles", {"principalRole": {"name": user}})
        api("PUT", f"/principals/{user}/principal-roles", {"principalRole": {"name": user}})
        api("PUT", f"/principal-roles/{user}/catalog-roles/shiosai", {"catalogRole": {"name": role}})
    return code == 201


def remove(user, role):
    with management() as api:
        for path in (f"/principals/{user}", f"/principal-roles/{user}", f"/catalogs/shiosai/catalog-roles/{role}"):
            api("DELETE", path)
