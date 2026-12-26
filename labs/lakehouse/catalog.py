"""access.json のとおりに、Polaris のカタログ、名前空間、役割、利用者を作る。何度動かしても同じ結果になる。

    python3 labs/lakehouse/catalog.py          作る（足りないものだけ）
    python3 labs/lakehouse/catalog.py show     いま Polaris にある権限の一覧

利用者の認証情報は、Secret の polaris-<利用者> に保存する。
"""
import json
import sys
import urllib.parse
from pathlib import Path

import kube

want = json.loads((Path(__file__).parent / "access.json").read_text())
name = want["catalog"]
EXISTS = (409,)


def token(credential):
    client, secret = credential.split(":")
    form = {"grant_type": "client_credentials", "client_id": client, "client_secret": secret, "scope": "PRINCIPAL_ROLE:ALL"}
    return json.loads(kube.http("POST", url + "/api/catalog/v1/oauth/tokens", urllib.parse.urlencode(form).encode())[1])["access_token"]


def api(method, path, body=None, allow=()):
    code, raw = kube.http(method, url + "/api" + path, None if body is None else json.dumps(body).encode(),
                          {"Authorization": "Bearer " + bearer, "Content-Type": "application/json"}, allow)
    return code, json.loads(raw) if raw else None


def grants(role):
    """役割がいま持つ権限を、(場所, 権限) の集合で返す。場所は、カタログ全体なら *、名前空間ならその名前"""
    found = api("GET", f"/management/v1/catalogs/{name}/catalog-roles/{role}/grants")[1]["grants"]
    return {("*" if g["type"] == "catalog" else ".".join(g["namespace"]), g["privilege"]) for g in found}


def create():
    where = "s3://shiosai-lake/warehouse"
    api("POST", "/management/v1/catalogs", {"catalog": {
        "name": name, "type": "INTERNAL", "properties": {"default-base-location": where},
        "storageConfigInfo": {"storageType": "S3", "allowedLocations": [where], "region": "us-east-1",
                              "endpoint": "http://rustfs-svc:9000", "pathStyleAccess": True}}}, EXISTS)
    for space in want["namespaces"]:
        api("POST", f"/catalog/v1/{name}/namespaces", {"namespace": [space]}, EXISTS)
    for role, places in want["roles"].items():
        api("POST", f"/management/v1/catalogs/{name}/catalog-roles", {"catalogRole": {"name": role}}, EXISTS)
        wanted, now = {(place, p) for place, ps in places.items() for p in ps}, grants(role)
        for place, privilege in sorted(wanted ^ now):      # 足りない権限を付け、余分な権限を外す
            grant = {"type": "catalog"} if place == "*" else {"type": "namespace", "namespace": place.split(".")}
            add = (place, privilege) in wanted
            api("PUT" if add else "POST", f"/management/v1/catalogs/{name}/catalog-roles/{role}/grants",
                {"grant": {**grant, "privilege": privilege}})
    for user, role in want["users"].items():
        code, made = api("POST", "/management/v1/principals", {"principal": {"name": user}}, EXISTS)
        if code == 201:                                    # 認証情報は、作ったときの一度だけ返る
            c = made["credentials"]
            kube.save_secret(f"polaris-{user}", credential=f"{c['clientId']}:{c['clientSecret']}")
        api("POST", "/management/v1/principal-roles", {"principalRole": {"name": user}}, EXISTS)
        api("PUT", f"/management/v1/principals/{user}/principal-roles", {"principalRole": {"name": user}})
        api("PUT", f"/management/v1/principal-roles/{user}/catalog-roles/{name}", {"catalogRole": {"name": role}})


def show():
    for role in want["roles"]:
        users = [u for u, r in want["users"].items() if r == role]
        print(f"{role}（利用者 {'、'.join(users)}）")
        for place in sorted({p for p, _ in grants(role)}):
            print(f"  {place:<10}{', '.join(sorted(p for w, p in grants(role) if w == place))}")


with kube.forward("polaris", 8181) as url:
    bearer = token(kube.secret("polaris-root")["credential"])
    if sys.argv[1:] != ["show"]:
        create()
    show()
