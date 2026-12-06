"""SapaBantu: offline-first aid eligibility + nearest service finder.

Built for underserved communities with low bandwidth: pure Python stdlib,
no network, explainable rules, SMS-style text queries in Indonesian.
"""
import json, math, os, re
from dataclasses import dataclass, field

DATA = os.path.join(os.path.dirname(__file__), "data", "directory.json")

@dataclass
class Household:
    income_monthly_idr: int
    members: int
    children_school: int = 0
    elderly: int = 0
    disabled: int = 0
    pregnant: int = 0
    has_bpjs: bool = False
    disaster_affected: bool = False
    lat: float = 0.0
    lon: float = 0.0

    @property
    def per_capita(self):
        return self.income_monthly_idr / max(1, self.members)

# Explainable program rules: (name, check -> (eligible, reasons))
def _pkh(h):
    r = []
    if h.per_capita <= 600_000: r.append(f"pendapatan per kapita Rp{h.per_capita:,.0f} <= Rp600.000")
    else: return False, [f"pendapatan per kapita Rp{h.per_capita:,.0f} > Rp600.000"]
    comp = h.children_school + h.elderly + h.disabled + h.pregnant
    if comp: r.append(f"ada {comp} anggota rentan (anak sekolah/lansia/disabilitas/hamil)")
    else: return False, r + ["tidak ada komponen rentan"]
    return True, r

def _bpjs_pbi(h):
    if h.has_bpjs: return False, ["sudah punya BPJS"]
    if h.per_capita <= 500_000: return True, [f"per kapita Rp{h.per_capita:,.0f} <= Rp500.000", "belum punya BPJS"]
    return False, [f"per kapita Rp{h.per_capita:,.0f} > Rp500.000"]

def _kip(h):
    if h.children_school and h.per_capita <= 750_000:
        return True, [f"{h.children_school} anak sekolah", f"per kapita Rp{h.per_capita:,.0f} <= Rp750.000"]
    return False, ["butuh anak sekolah dan per kapita <= Rp750.000"]

def _sembako(h):
    if h.per_capita <= 450_000: return True, [f"per kapita Rp{h.per_capita:,.0f} <= Rp450.000"]
    return False, [f"per kapita Rp{h.per_capita:,.0f} > Rp450.000"]

def _bencana(h):
    return (True, ["terdampak bencana"]) if h.disaster_affected else (False, ["tidak terdampak bencana"])

PROGRAMS = {
    "PKH (Program Keluarga Harapan)": _pkh,
    "BPJS PBI (iuran dibayar pemerintah)": _bpjs_pbi,
    "KIP (Kartu Indonesia Pintar)": _kip,
    "Bantuan Sembako": _sembako,
    "Bantuan Bencana": _bencana,
}

def check_eligibility(h):
    out = []
    for name, fn in PROGRAMS.items():
        ok, reasons = fn(h)
        out.append({"program": name, "eligible": ok, "reasons": reasons})
    return out

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * R * math.asin(math.sqrt(a))

def load_directory(path=DATA):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def nearest_services(h, kind=None, limit=3, directory=None):
    directory = directory if directory is not None else load_directory()
    rows = []
    for s in directory:
        if kind and s["kind"] != kind:
            continue
        d = haversine_km(h.lat, h.lon, s["lat"], s["lon"])
        rows.append({**s, "distance_km": round(d, 2),
                     "walk_minutes": round(d / 4.5 * 60)})
    return sorted(rows, key=lambda r: r["distance_km"])[:limit]

KEYWORDS = {
    "posyandu": "health", "puskesmas": "health", "sakit": "health",
    "sekolah": "education", "beasiswa": "education",
    "bansos": "social", "sembako": "social", "pkh": "social",
    "bencana": "disaster", "banjir": "disaster", "posko": "disaster",
}

def parse_sms(text):
    """Parse an SMS-style query like 'BANSOS 4 orang 1200000 2 anak'."""
    t = text.lower()
    kind = next((v for k, v in KEYWORDS.items() if k in t), None)
    nums = [int(n.replace(".", "")) for n in re.findall(r"\d[\d.]*", t)]
    members = nums[0] if nums and nums[0] <= 20 else 1
    income = max([n for n in nums if n >= 100_000], default=0)
    children = 0
    m = re.search(r"(\d+)\s*anak", t)
    if m: children = int(m.group(1))
    return {"kind": kind, "members": members, "income": income, "children_school": children}

def report(h):
    lines = [f"Keluarga {h.members} orang, pendapatan Rp{h.income_monthly_idr:,}/bulan "
             f"(per kapita Rp{h.per_capita:,.0f})"]
    for r in check_eligibility(h):
        mark = "LAYAK " if r["eligible"] else "belum "
        lines.append(f"[{mark}] {r['program']}: " + "; ".join(r["reasons"]))
    return "\n".join(lines)

if __name__ == "__main__":
    demo = Household(1_200_000, 4, children_school=2, elderly=1,
                     lat=0.5071, lon=101.4478)  # Pekanbaru
    print(report(demo))
    print("\nLayanan terdekat:")
    for s in nearest_services(demo):
        print(f"- {s['name']} ({s['kind']}) {s['distance_km']} km, jalan {s['walk_minutes']} menit")
