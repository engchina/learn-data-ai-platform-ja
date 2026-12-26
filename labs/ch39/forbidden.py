"""第39章：API の利用者 metrics で、mart と market の表を開いてみる（metrics-api の Pod の中で動く）"""
import os

from pyiceberg.catalog import load_catalog

catalog = load_catalog("shiosai", type="rest", uri="http://polaris:8181/api/catalog", warehouse="shiosai", scope="PRINCIPAL_ROLE:ALL",
                       credential=os.environ["POLARIS_CREDENTIAL"], **{"oauth2-server-uri": "http://polaris:8181/api/catalog/v1/oauth/tokens"})
for name in ("mart.daily_gmv", "market.orders", "market.sellers"):
    try:
        print(f"{name}：読めました（{catalog.load_table(name).scan().count():,} 行）")
    except Exception as e:
        print(f"{name}：断られました（{type(e).__name__}）")
