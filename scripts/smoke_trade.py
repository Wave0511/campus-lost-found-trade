"""通过运行中的 HTTP API 演示草稿、审核、下单、完成；仅使用转售演示账号。"""

import argparse
import json
from pathlib import Path

import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / ".local" / "trade-demo-accounts.json").read_text(encoding="utf-8"))
    accounts = {account["role"]: account for account in data["accounts"]}
    headers = {}
    with httpx.Client(base_url=args.base_url, timeout=30) as client:
        def call(method, path, role="admin", **kwargs):
            response = client.request(method, "/api/v1" + path, headers=headers.get(role), **kwargs)
            response.raise_for_status()
            body = response.json()
            if body["code"] != 0:
                raise RuntimeError(body["message"])
            return body["data"]

        for role, account in accounts.items():
            token = call("POST", "/auth/login", role, json={
                "student_no": account["student_no"], "password": account["password"],
            })
            headers[role] = {"Authorization": f"Bearer {token['access_token']}"}
        result = call("GET", f"/found-items/{data['source_found_id']}/circulation")
        if result["product_id"] is None:
            call("POST", "/admin/circulation/scan")
            result = call("GET", f"/found-items/{data['source_found_id']}/circulation")
        product_id = result["product_id"]
        product = call("GET", f"/admin/products/{product_id}")
        if product["status"] == "sold":
            print(f"Demo already completed: source={data['source_found_id']}, product={product_id}")
            return
        if product["status"] == "draft":
            call("PATCH", f"/admin/products/{product_id}/draft", json={
                "title": "演示：蓝色书包", "description": "线下交接测试商品，仅演示使用",
                "price": "25.00", "seller_id": accounts["finder"]["id"],
                "disposal_basis": "本地虚构演示物品，不涉及实际处置",
            })
            call("POST", f"/admin/products/{product_id}/approve", json={
                "custody_confirmed": True, "public_content_confirmed": True,
            })
        existing = call("GET", "/orders", "buyer")["items"]
        order = next((order for order in existing if order["product_id"] == product_id and order["status"] == "pending"), None)
        if order is None:
            order = call("POST", "/orders", "buyer", json={"product_id": product_id})
        call("POST", f"/orders/{order['id']}/complete", "buyer")
        result = call("GET", f"/products/{product_id}", "buyer")
        if result["status"] != "sold" or result["source_found_id"] != data["source_found_id"]:
            raise RuntimeError("Unexpected product state or provenance")
        print(f"HTTP flow passed: source={data['source_found_id']}, product={product_id}, order={order['id']}")


if __name__ == "__main__":
    main()
