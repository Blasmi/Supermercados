#!/usr/bin/env python3
"""Actualiza docs/prices.json con precios reales.
Ahora mismo lee Mercadona (almacén de Valencia). Los demás supermercados
conservan su precio estimado hasta que añadas un lector (ver FETCHERS)."""
import json, sys, time, unicodedata, urllib.request, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "prices.json"
SUPERS = ["Mercadona", "Carrefour", "Lidl", "Dia", "Consum"]
FACTORS = [1.0, 1.10, 0.95, 1.0, 1.06]  # estimación inicial de los otros súper respecto a Mercadona (aproximada)
WH = "vlc1"  # almacén de Mercadona (Valencia). Cámbialo si quieres otra zona.
BASE = "https://tienda.mercadona.es/api"

def R(inc, exc=(), mode="ref", scale=1, size=None):
    # mode "ref": usa precio por kg/L * scale (scale = kg o L del formato). mode "unit": precio del envase.
    return dict(inc=inc, exc=list(exc), mode=mode, scale=scale, size=size)

FOOD = ["zumo", "mermelada", "compota", "pure", "refresco", "bebida", "salsa", "helado", "yogur", "batido", "snack", "mezcla", "deshidrat"]
# id, nombre, formato, precio estimado en Mercadona, regla de búsqueda en Mercadona
ITEMS = [
 ("nescafe", "Café soluble (tipo Nescafé)", "200 g", 4.0, R(["cafe","soluble"], ["descafeinado","capsula","vainilla","latte"], scale=.2)),
 ("platanos", "Plátanos", "1 kg", 1.85, R(["platano"], FOOD + ["chips","frito","maduro"])),
 ("fruta", "Fruta (manzanas como referencia)", "1 kg", 2.10, R(["manzana"], FOOD + ["asada","sidra","vinagre"])),
 ("kebab", "Kebab", "1 ud", 3.5, R(["kebab"], [], "unit")),
 ("patatas", "Patatas", "1 kg", 1.50, R(["patata"], FOOD + ["frita","chips","congelad","puré","gajos","bravas","nueva"])),
 ("guacamole", "Guacamole", "1 ud", 2.0, R(["guacamole"], [], "unit")),
 ("frutosrojos", "Frutos rojos congelados", "300 g", 2.5, R(["frutos rojos"], ["yogur","mermelada","zumo"], scale=.3)),
 ("pasta", "Pasta (espaguetis)", "500 g", .99, R(["espagueti"], ["integral","huevo","fresca","salsa"], scale=.5)),
 ("pan", "Pan de barra", "1 ud", .45, R(["barra"], ["integral","rustica","cereales","sandwich","hamburguesa","pizza","chocolate","tostada"], "unit")),
 ("barbacoa", "Salsa barbacoa (cero)", "1 ud", 1.5, R(["salsa","barbacoa"], [], "unit")),
 ("huevos", "Huevos M", "docena", 2.75, R(["huevo"], ["codorniz","cocido","liquido","pasta"], "unit", size=12)),
 ("yogprot", "Yogur proteico", "1 ud", 1.5, R(["yogur","proteina"], [], "unit")),
 ("leche", "Leche entera", "1 L", .95, R(["leche","entera"], ["lactosa","condensada","evaporada","cabra","avena","soja","almendra","arroz","crema"])),
 ("hamburguesa", "Hamburguesa de vacuno", "400 g", 2.8, R(["hamburguesa","vacuno"], ["pan","queso"], scale=.4)),
 ("picada", "Carne picada", "500 g", 3.55, R(["carne picada"], ["hamburguesa","albondiga"], scale=.5)),
 ("jamon", "Jamón cocido", "200 g", 2.3, R(["jamon cocido"], ["pavo","curado","serrano","paleta","york light"], scale=.2)),
 ("pizza", "Pizza", "1 ud", 2.2, R(["pizza"], ["masa","base","harina","salsa"], "unit")),
 ("atun", "Atún en lata", "pack 3", 3.2, R(["atun","claro","aceite"], ["girasol","ensalada","tomate","escabeche"], "unit")),
 ("arenagato", "Arena para gato", "5 kg", 4.0, R(["arena","gato"], [], scale=5)),
 ("tomate", "Tomates", "1 kg", 2.25, R(["tomate"], FOOD + ["frito","triturado","natural","pelado","ketchup","seco","concentrado","cherry","rama","conserva"])),
 ("pantortitas", "Pan de tortitas (wraps)", "1 ud", 1.4, R(["tortilla","trigo"], ["patata","chips","maiz"], "unit")),
 ("panhamb", "Pan de hamburguesa", "1 ud", 1.1, R(["pan","hamburguesa"], [], "unit")),
 ("yogur", "Yogur natural", "pack 4", 1.1, R(["yogur","natural"], ["griego","desnatado","azucarado","azucar","soja","bifidus"], "unit")),
 ("capsulas", "Cápsulas de café", "1 ud", 2.5, R(["capsula","cafe"], ["descafeinado"], "unit")),
 ("tomatefrito", "Tomate frito", "400 g", .9, R(["tomate frito"], ["chorizo","bacon","pasta","bolonesa","verduras"], scale=.4)),
 ("aftershave", "Aftershave", "1 ud", 3.5, R(["after shave"], [], "unit")),
 ("pavo", "Pechuga de pavo", "200 g", 2.1, R(["pechuga","pavo"], ["fresca","filete","ahumad"], scale=.2)),
 ("papelcocina", "Papel de cocina", "1 ud", 2.7, R(["papel","cocina"], [], "unit")),
 ("papelbano", "Papel higiénico", "1 ud", 3.5, R(["papel","higienico"], [], "unit")),
 ("monster", "Bebida energética (tipo Monster)", "500 ml", .95, R(["bebida","energetica"], [], scale=.5)),
 ("pilas", "Pilas", "1 ud", 2.5, R(["pilas"], [], "unit")),
 ("dientes", "Pasta de dientes", "1 ud", 1.6, R(["dentifric"], [], "unit")),
 ("gelatinas", "Gelatinas", "1 ud", 1.0, R(["gelatina"], ["neutra"], "unit")),
 ("espuma", "Espuma de afeitar", "1 ud", 1.6, R(["espuma","afeitar"], [], "unit")),
]

def norm(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; precios-bot)", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def mercadona_products():
    prods = {}
    for c in get(f"{BASE}/categories/?lang=es&wh={WH}")["results"]:
        for sub in c.get("categories", []):
            try:
                d = get(f"{BASE}/categories/{sub['id']}/?lang=es&wh={WH}")
            except Exception as e:
                print("  aviso: categoría", sub.get("id"), "no disponible:", e)
                continue
            for g in d.get("categories", []):
                for p in g.get("products", []):
                    prods[p["id"]] = p
            time.sleep(0.3)
    return list(prods.values())

def matches(name, rule):
    n = norm(name)
    return all(norm(w) in n for w in rule["inc"]) and not any(norm(w) in n for w in rule["exc"])

def price_of(p, rule):
    pi = p.get("price_instructions") or {}
    try:
        if rule["mode"] == "ref":
            if str(pi.get("reference_format", "")).lower() not in ("kg", "l"):
                return None
            v = float(pi["reference_price"]) * rule["scale"]
        else:
            if rule["size"] and float(pi.get("unit_size") or 0) != rule["size"]:
                return None
            v = float(pi["unit_price"])
    except (KeyError, ValueError, TypeError):
        return None
    return round(v, 2)

# Para añadir otro súper: crea una función que devuelva {id_del_item: precio} y regístrala aquí
# con su posición en SUPERS (0=Mercadona, 1=Carrefour, 2=Lidl, 3=Dia, 4=Consum).
def fetch_mercadona(data):
    prods = mercadona_products()
    print(f"Mercadona: {len(prods)} productos leídos")
    if not prods:
        raise RuntimeError("No se pudo leer Mercadona")
    found = {}
    for it in ITEMS:
        rule, old = it[4], it[3]
        cands = [v for p in prods if matches(p.get("display_name", ""), rule)
                 for v in [price_of(p, rule)] if v and 0.5 * old <= v <= 2 * old]
        if cands:
            found[it[0]] = min(cands)
            print(f"  {it[1]}: {old} -> {found[it[0]]} ({len(cands)} candidatos)")
        else:
            print(f"  {it[1]}: sin coincidencia fiable, se mantiene {old}")
    return found

FETCHERS = {0: fetch_mercadona}

def seed():
    return {"updated": None, "supermarkets": SUPERS, "items": [
        {"id": i, "name": n, "unit": u, "prices": [round(p * f, 2) for f in FACTORS], "auto": [False] * len(SUPERS)} for i, n, u, p, _ in ITEMS]}

def main():
    if "--init" in sys.argv or not OUT.exists():
        OUT.write_text(json.dumps(seed(), ensure_ascii=False, indent=1), encoding="utf-8")
        if "--init" in sys.argv:
            return
    data = json.loads(OUT.read_text(encoding="utf-8"))
    ok = False
    for col, fn in FETCHERS.items():
        try:
            found = fn(data)
        except Exception as e:
            print("ERROR", SUPERS[col], e)
            continue
        for item in data["items"]:
            if item["id"] in found:
                item["prices"][col] = found[item["id"]]
                item["auto"][col] = True
                ok = True
    if not ok:
        sys.exit("No se actualizó ningún precio")
    data["updated"] = datetime.date.today().isoformat()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__":
    main()
