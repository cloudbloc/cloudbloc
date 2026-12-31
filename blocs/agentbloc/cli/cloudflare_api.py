"""Cloudflare operations that must not put credential values into Terraform."""

import http.client
import json
import os
import re


class Cloudflare:
    def __init__(self, account: str = ""):
        self.account = account
        self.token = os.environ.get("CLOUDFLARE_API_TOKEN")
        if not self.token or not self.token.isascii() or not self.token.isprintable():
            raise ValueError("Set CLOUDFLARE_API_TOKEN in the operator environment.")

    def request(self, path: str, body: dict | None = None):
        # Use a fixed origin and never forward authorization on redirects.
        connection = http.client.HTTPSConnection("api.cloudflare.com", timeout=30)
        try:
            connection.request(
                "GET" if body is None else "POST", "/client/v4" + path,
                body=json.dumps(body) if body is not None else None,
                headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json"},
            )
            response = connection.getresponse()
            if not 200 <= response.status < 300:
                raise ValueError(f"Cloudflare returned HTTP {response.status}. Check permissions and resource ownership.")
            data = json.loads(response.read())
            if not isinstance(data, dict) or data.get("success") is not True:
                raise ValueError("Cloudflare did not confirm the operation.")
            return data["result"]
        except (OSError, http.client.HTTPException, UnicodeError, json.JSONDecodeError):
            raise ValueError("Cloudflare request failed. Check remote state before retrying.") from None
        finally:
            connection.close()

    def discover(self, hostname: str) -> dict:
        """Look up the most specific active zone visible to the operator."""
        if not re.fullmatch(r"[a-z0-9.-]{1,253}", hostname):
            raise ValueError("Invalid hostname.")
        labels = hostname.split(".")
        for index in range(1, len(labels) - 1):
            name = ".".join(labels[index:])
            zones = self.request(f"/zones?name={name}&status=active")
            if not zones:
                continue
            if len(zones) != 1 or zones[0]["name"] != name:
                raise ValueError("Ambiguous Cloudflare zone. Supply explicit IDs.")
            zone = zones[0]
            account = zone["account"]["id"]
            if not re.fullmatch("[a-f0-9]{32}", account):
                raise ValueError("Invalid account ID.")
            org = self.request(f"/accounts/{account}/access/organizations")
            match = re.fullmatch(r"([a-z0-9-]+)\.cloudflareaccess\.com", org["auth_domain"])
            if not match:
                raise ValueError("Cannot identify the Zero Trust team. Supply explicit settings.")
            return dict(account=account, zone=zone["id"], team=match[1])
        raise ValueError("No matching active Cloudflare zone visible to this token.")

    def check_hostname(self, zone: str, hostname: str, *, fresh: bool) -> None:
        info = self.request(f"/zones/{zone}")
        if info["account"]["id"] != self.account or not hostname.endswith("." + info["name"]):
            raise ValueError("Hostname, account and zone do not match.")
        if self.request(f"/zones/{zone}/dns_records?name={hostname}") != []:
            raise ValueError("DNS record already exists. Use a fresh dedicated hostname.")
        if fresh and self.request(f"/accounts/{self.account}/access/apps?domain={hostname}&exact=true") != []:
            raise ValueError("Access application already exists. Use a fresh dedicated hostname.")

    def issue(self, hostname: str) -> dict:
        return self.request(f"/accounts/{self.account}/access/service_tokens",
                            {"name": f"Agentbloc {hostname}", "duration": "8760h"})

    def connector_token(self, tunnel: str) -> str:
        if not re.fullmatch(r"[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}", tunnel):
            raise ValueError("Invalid tunnel ID.")
        value = self.request(f"/accounts/{self.account}/cfd_tunnel/{tunnel}/token")
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Missing tunnel token.")
        return value
