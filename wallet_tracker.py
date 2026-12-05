#!/usr/bin/env python3
"""Read-only on-chain wallet tracker. Never guesses wallet ownership."""
import json, os, urllib.request
from datetime import datetime, timezone

REGISTRY="wallet-registry.json"
OUT="wallet-tracker.json"
REPORT="wallet-tracker.md"

def load_registry():
    try:
        with open(REGISTRY, encoding="utf-8") as f:
            data=json.load(f)
        return data if isinstance(data,dict) else {"wallets":[]}
    except Exception:
        return {"wallets":[]}

def helius_assets(address, api_key):
    url="https://mainnet.helius-rpc.com/?api-key="+api_key
    payload=json.dumps({"jsonrpc":"2.0","id":"wallet-tracker","method":"getAssetsByOwner",
        "params":{"ownerAddress":address,"page":1,"limit":1000,
                  "displayOptions":{"showFungible":True}}}).encode()
    req=urllib.request.Request(url,data=payload,headers={"Content-Type":"application/json","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=25) as response:
        result=json.loads(response.read().decode("utf-8"))
    if result.get("error"):
        raise RuntimeError(str(result["error"])[:220])
    return result.get("result",{}).get("items",[])

def main():
    registry=load_registry()
    wallets=registry.get("wallets",[])
    api_key=os.environ.get("HELIUS_API_KEY","").strip()
    records=[]
    for entry in wallets:
        address=str(entry.get("address","")).strip()
        chain=str(entry.get("chain","")).lower()
        if not address:
            continue
        row={"name":entry.get("name") or "Unknown wallet","category":entry.get("category","whale"),
             "chain":chain,"address":address,"identity_status":entry.get("identity_status","unverified"),
             "source":entry.get("source"),"assets":None,"asset_count":None,"status":"not_configured"}
        if chain=="solana" and api_key:
            try:
                assets=helius_assets(address,api_key)
                tokens=[]
                for asset in assets:
                    token=asset.get("token_info") or {}
                    amount=token.get("balance")
                    decimals=token.get("decimals")
                    if amount is not None:
                        try: human=float(amount)/(10**int(decimals or 0))
                        except (TypeError,ValueError,OverflowError): human=None
                        tokens.append({"symbol":token.get("symbol") or asset.get("content",{}).get("metadata",{}).get("symbol"),
                                       "amount":human,"mint":asset.get("id")})
                row.update({"assets":tokens[:100],"asset_count":len(assets),"status":"ok","provider":"Helius DAS"})
            except Exception as exc:
                row.update({"status":"api_error","error":str(exc)[:240],"provider":"Helius DAS"})
        elif chain=="solana":
            row["status"]="missing_helius_api_key"
        else:
            row["status"]="chain_not_enabled"
        records.append(row)
    result={"generatedAt":datetime.now(timezone.utc).isoformat(),"provider":"Helius DAS (Solana)",
            "wallet_count":len(records),"wallets":records,
            "note":"Wallet ownership is not inferred. Labels require a verified public source."}
    with open(OUT,"w",encoding="utf-8") as f: json.dump(result,f,ensure_ascii=False,indent=2)
    lines=["# WHALE WALLET / SMART MONEY TRACKER","",
           "Updated: "+result["generatedAt"],"",
           "On-chain balances of registered addresses; not exchange trade flow.",""]
    if not records:
        lines += ["**No addresses registered yet.**","",
                  "Add verified addresses to wallet-registry.json. Do not add addresses based only on rumors."]
    for row in records:
        lines += ["## "+str(row["name"])+" · "+str(row["category"]).upper(),
                  "- Chain: "+str(row["chain"]),
                  "- Address: "+row["address"],
                  "- Identity: "+str(row["identity_status"]),
                  "- Status: "+str(row["status"])]
        if row.get("asset_count") is not None:
            lines.append("- Assets returned by API: "+str(row["asset_count"]))
        if row.get("error"): lines.append("- Error: "+row["error"])
        lines.append("")
    lines += ["## Notes","- Helius key is read only from GitHub Secret HELIUS_API_KEY.",
              "- An unknown address is not labelled as a fund or whale without evidence.",
              "- Balances do not show complete buy/sell history or profit."]
    report="\n".join(lines)+"\n"
    with open(REPORT,"w",encoding="utf-8") as f: f.write(report)
    summary=os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary,"a",encoding="utf-8") as f: f.write(report)
    print(report)

if __name__=="__main__": main()
