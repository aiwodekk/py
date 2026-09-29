import base64
import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal, ROUND_DOWN

import httpx
from cryptography import x509
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

logger = logging.getLogger(__name__)

API_BASE = "https://api.mch.weixin.qq.com"
CERT_URI = "/v3/certificates"
PREFIX_SHA256_RSA2048 = "WECHATPAY2-SHA256-RSA2048"

# 私钥 PEM 环境变量名：CI/CD 环境可通过该变量注入，避免依赖镜像内文件
PRIVATE_KEY_ENV_VAR = "WXPAY_PRIVATE_KEY_PEM"


def _load_private_key(path: str) -> rsa.RSAPrivateKey:
    """优先读环境变量注入的 PEM，其次读文件路径。"""
    pem = os.environ.get(PRIVATE_KEY_ENV_VAR)
    if pem:
        return serialization.load_pem_private_key(pem.encode("utf-8"), password=None)
    with open(path, "rb") as f:
        return serialization.load_pem_private_key(f.read(), password=None)


def _now_str() -> str:
    return str(int(time.time()))


def _nonce() -> str:
    return uuid.uuid4().hex


def _yuan_to_fen(amount) -> int:
    """元 → 分"""
    return int((Decimal(str(amount)) * 100).quantize(Decimal("1"), rounding=ROUND_DOWN))


def _fen_to_yuan(amount) -> Decimal:
    """分 → 元"""
    return Decimal(str(amount)) / Decimal("100")


def _amounts_match(paid_yuan: Decimal, expected_yuan) -> bool:
    """比较微信实付金额与订单应付金额是否一致(单位分比较，避免浮点误差)。"""
    return _yuan_to_fen(paid_yuan) == _yuan_to_fen(expected_yuan)


def _build_authorization(method: str, url_path: str, body: str, mchid: str, serial_no: str, private_key) -> str:
    timestamp = _now_str()
    nonce = _nonce()
    message = f"{method}\n{url_path}\n{timestamp}\n{nonce}\n{body}\n"
    signature = private_key.sign(
        message.encode("utf-8"),
        padding.PKCS1v15(),
        hashes.SHA256(),
    )
    return (
        f"{PREFIX_SHA256_RSA2048} mchid=\"{mchid}\",nonce_str=\"{nonce}\","
        f"timestamp=\"{timestamp}\",serial_no=\"{serial_no}\",signature=\"{base64.b64encode(signature).decode()}\""
    )


class WeChatPayV3:
    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.app_id = self.settings.WXPAY_APP_ID
        self.mchid = self.settings.WXPAY_MERCHANT_ID
        self.api_v3_key = self.settings.WXPAY_API_V3_KEY
        self.notify_url = self.settings.WXPAY_NOTIFY_URL
        self.serial_no = self.settings.WXPAY_SERIAL_NO
        self._private_key = _load_private_key(self.settings.WXPAY_PRIVATE_KEY_PATH)
        self._platform_certs = {}  # serial -> public key

    def _request(self, method: str, url_path: str, data: dict):
        body = "" if method == "GET" else json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        auth = _build_authorization(method, url_path, body, self.mchid, self.serial_no, self._private_key)
        url = API_BASE + url_path
        timeout = httpx.Timeout(15.0)
        if method == "GET":
            resp = httpx.get(
                url,
                headers={"Authorization": auth, "Accept": "application/json", "User-Agent": "python"},
                timeout=timeout,
            )
        else:
            resp = httpx.request(
                method,
                url,
                content=body,
                headers={
                    "Authorization": auth,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "User-Agent": "python",
                },
                timeout=timeout,
            )
        if resp.status_code >= 300:
            raise RuntimeError(f"微信支付请求失败 HTTP {resp.status_code}: {resp.text}")
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    # ---------- 平台证书 ----------
    def _load_platform_certs(self):
        """通过 /v3/certificates 拉取并缓存平台证书(公钥)。"""
        if self._platform_certs:
            return self._platform_certs
        try:
            data = self._request("GET", CERT_URI, data={})
        except Exception:
            return self._platform_certs
        for item in data.get("data", []):
            serial = item.get("serial_no")
            enc = item.get("encrypt_certificate", {})
            try:
                pub_pem = self._decrypt_certificate(enc)
                pub_key = x509.load_pem_x509_certificate(pub_pem.encode("utf-8")).public_key()
                self._platform_certs[serial] = pub_key
            except Exception:
                continue
        return self._platform_certs

    def _decrypt_certificate(self, enc: dict) -> str:
        nonce = enc.get("nonce")
        associated = enc.get("associated_data") or ""
        ciphertext = enc.get("ciphertext")
        plaintext = AESGCM(self.api_v3_key.encode("utf-8")).decrypt(
            nonce.encode("utf-8"), base64.b64decode(ciphertext), associated.encode("utf-8")
        )
        return plaintext.decode("utf-8")

    # ---------- JSAPI 统一下单 ----------
    def jsapi_prepay(self, out_trade_no: str, description: str, amount_yuan, openid: str) -> str:
        total_fen = _yuan_to_fen(amount_yuan)
        data = {
            "appid": self.app_id,
            "mchid": self.mchid,
            "description": description,
            "out_trade_no": out_trade_no,
            "notify_url": self.notify_url,
            "amount": {"total": total_fen, "currency": "CNY"},
            "payer": {"openid": openid},
        }
        resp = self._request("POST", "/v3/pay/transactions/jsapi", data)
        prepay_id = resp.get("prepay_id")
        if not prepay_id:
            raise RuntimeError(f"微信统一下单未返回 prepay_id: {resp}")
        return prepay_id

    # ---------- 小程序调起支付参数 ----------
    def build_request_payment(self, prepay_id: str) -> dict:
        nonce = _nonce()
        timestamp = _now_str()
        package = f"prepay_id={prepay_id}"
        message = f"{self.app_id}\n{timestamp}\n{nonce}\n{package}\n"
        signature = self._private_key.sign(
            message.encode("utf-8"), padding.PKCS1v15(), hashes.SHA256()
        )
        return {
            "appId": self.app_id,
            "timeStamp": timestamp,
            "nonceStr": nonce,
            "package": package,
            "signType": "RSA",
            "paySign": base64.b64encode(signature).decode("utf-8"),
        }

    # ---------- 订单查询 ----------
    def query_order(self, out_trade_no: str) -> dict:
        url_path = f"/v3/pay/transactions/out-trade-no/{out_trade_no}?mchid={self.mchid}"
        return self._request("GET", url_path, data={})

    # ---------- 关闭订单 ----------
    def close_order(self, out_trade_no: str):
        data = {"mchid": self.mchid}
        self._request("POST", f"/v3/pay/transactions/out-trade-no/{out_trade_no}/close", data)

    # ---------- 退款 ----------
    def refund(self, out_trade_no: str, out_refund_no: str, total_yuan, refund_yuan, reason: str = ""):
        data = {
            "out_trade_no": out_trade_no,
            "out_refund_no": out_refund_no,
            "reason": reason,
            "amount": {
                "refund": _yuan_to_fen(refund_yuan),
                "total": _yuan_to_fen(total_yuan),
                "currency": "CNY",
            },
        }
        return self._request("POST", "/v3/refund/domestic/refunds", data)

    # ---------- 回调验签与解密 ----------
    def verify_and_decrypt(self, headers: dict, body: str) -> dict:
        timestamp = headers.get("Wechatpay-Timestamp") or headers.get("wechatpay-timestamp")
        nonce = headers.get("Wechatpay-Nonce") or headers.get("wechatpay-nonce")
        signature = headers.get("Wechatpay-Signature") or headers.get("wechatpay-signature")
        serial = headers.get("Wechatpay-Serial") or headers.get("wechatpay-serial")
        if not all([timestamp, nonce, signature, serial]):
            raise RuntimeError("回调缺少必要的验签头")
        self._load_platform_certs()
        pub_key = self._platform_certs.get(serial)
        if pub_key is None:
            raise RuntimeError(f"找不到序列号 {serial} 对应的微信平台证书")
        message = f"{timestamp}\n{nonce}\n{body}\n"
        try:
            pub_key.verify(
                base64.b64decode(signature),
                message.encode("utf-8"),
                padding.PKCS1v15(),
                hashes.SHA256(),
            )
        except Exception:
            raise RuntimeError("微信支付回调签名验证失败")
        payload = json.loads(body)
        resource = payload.get("resource") or {}
        nonce_str = resource.get("nonce")
        associated = resource.get("associated_data") or ""
        ciphertext = resource.get("ciphertext")
        plaintext = AESGCM(self.api_v3_key.encode("utf-8")).decrypt(
            nonce_str.encode("utf-8"), base64.b64decode(ciphertext), associated.encode("utf-8")
        )
        return json.loads(plaintext.decode("utf-8"))
