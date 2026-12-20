"""Fetch the Electricity Networks Aotearoa (ENA) EDB network boundary layer from
NationalMap into geospatial/ena/. Published here with ENA's agreement (CC BY-ND 4.0:
attribute ENA, do not alter the boundaries).

Run from the repo root. Standard library only. Writes:
- geospatial/ena/ena_network_boundaries.geojson (EPSG:2193)
- geospatial/ena/manifest.csv (source, file, URL, SHA-256, bytes, retrieved)
- GITHUB_OUTPUT: changed=true|false; the job summary lists what was fetched

Needs a NationalMap (Koordinates) API key in the NATIONALMAP_API_KEY environment
variable. The key is never written to disk or printed.
"""

import csv
import datetime as dt
import hashlib
import json
import os
import sys
import urllib.parse
import urllib.request

UA = "TLC-nz-edb-comparison/1.0 (The Lines Company; github.com/The-Lines-Company)"
ALLOWED_HOSTS = {
    "data.nationalmap.co.nz",
}
ENA_LAYER = "layer-92225"  # NetworkBoundaries
ENA_WFS = "https://data.nationalmap.co.nz/services;key={key}/wfs"
MANIFEST = os.path.join("geospatial", "ena", "manifest.csv")
COLS = ["source", "file", "url", "sha256", "bytes", "retrieved"]

lines = []


def out(text=""):
    print(text)
    lines.append(text)


def finish(changed, code=0):
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        with open(p, "a") as fh:
            fh.write(f"changed={'true' if changed else 'false'}\n")
    p = os.environ.get("GITHUB_STEP_SUMMARY")
    if p:
        with open(p, "a") as fh:
            fh.write("\n".join(lines) + "\n")
    sys.exit(code)


class CheckRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_host(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(CheckRedirects)


def check_host(url):
    u = urllib.parse.urlparse(url)
    if u.scheme != "https" or (u.hostname or "").lower() not in ALLOWED_HOSTS:
        raise RuntimeError(f"refusing to download from host {u.hostname!r}")


def fetch(url, timeout=180):
    check_host(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with OPENER.open(req, timeout=timeout) as r:
        return r.read()


def read_manifest():
    if not os.path.exists(MANIFEST):
        return {}
    with open(MANIFEST, newline="") as fh:
        return {(r["source"], r["file"]): r for r in csv.DictReader(fh)}


def save(source, folder, name, data, public_url, manifest):
    sha = hashlib.sha256(data).hexdigest()
    key = (source, f"{folder}/{name}")
    if key in manifest and manifest[key]["sha256"] == sha:
        out(f"- {source} `{name}`: unchanged")
        return False
    status = "updated" if key in manifest else "new"
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "wb") as fh:
        fh.write(data)
    manifest[key] = {"source": source, "file": f"{folder}/{name}", "url": public_url,
                     "sha256": sha, "bytes": len(data),
                     "retrieved": dt.date.today().isoformat()}
    out(f"- {source} `{name}`: {status}, "
        f"{len(data) / 1e3:,.0f} KB, SHA-256 `{sha[:12]}`")
    return True


def main():
    manifest = read_manifest()
    changed, failed = False, False
    out("## ENA boundary fetch")
    out("")

    key = os.environ.get("NATIONALMAP_API_KEY", "").strip()
    public_url = "https://data.nationalmap.co.nz/layer/92225-networkboundaries/"
    if not key:
        out("- ENA: skipped (no NATIONALMAP_API_KEY secret set)")
        failed = True
    else:
        q = urllib.parse.urlencode({
            "service": "WFS", "version": "2.0.0", "request": "GetFeature",
            "typeNames": ENA_LAYER, "outputFormat": "json", "srsName": "EPSG:2193",
        })
        try:
            data = fetch(ENA_WFS.format(key=urllib.parse.quote(key, safe="")) + "?" + q)
            gj = json.loads(data)
            n = len(gj.get("features", []))
            if n == 0:
                raise RuntimeError("WFS returned no features")
            names = sorted({str(f.get("properties", {}).get("Name")) for f in gj["features"]})
            # Stable bytes so an unchanged layer isn't re-committed: drop the WFS response
            # timestamp, which changes on every request
            gj.pop("timeStamp", None)
            data = json.dumps(gj, sort_keys=True, separators=(",", ":")).encode()
            changed |= save("ENA", "geospatial/ena", "ena_network_boundaries.geojson",
                            data, public_url, manifest)
            out(f"  - {n} features: {', '.join(names)}")
        except Exception as e:
            failed = True
            msg = str(e).replace(key, "***")
            out(f"- ENA: **failed** ({msg})")

    if changed:
        os.makedirs(os.path.join("geospatial", "ena"), exist_ok=True)
        with open(MANIFEST, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=COLS)
            w.writeheader()
            w.writerows(sorted(manifest.values(), key=lambda r: (r["source"], r["file"])))
    finish(changed, 1 if failed and not changed else 0)


if __name__ == "__main__":
    main()
