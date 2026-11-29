"""Hedefleme seçeneklerini listeler (yazma yapmaz)."""
from meta import get, MetaError
def s(label, **p):
    try:
        d = get("search", **p).get("data", [])
    except MetaError as e:
        print(label, "HATA", e); return
    for r in d:
        print(f"{label} | {r.get('id')} | {r.get('name')} | {r.get('type','')} | {r.get('path','')} | {r.get('audience_size_upper_bound','')} | {(r.get('description') or '')[:80]}")
for q in ["Öğretmen", "Okul öncesi öğretmeni", "Anaokulu öğretmeni", "Preschool teacher", "Ebeveynlik", "Parenting", "Annelik", "Okul öncesi", "Eğitim", "Kindergarten teacher", "Early childhood educator", "Day care"]:
    s("ilgi:" + q, type="adinterest", q=q, locale="tr_TR", limit=6)
for q in ["Öğretmen", "Teacher", "Okul Müdürü", "Anaokulu", "Preschool", "Kreş", "Müdür"]:
    s("meslek:" + q, type="adworkposition", q=q, limit=6)
for q in ["Anaokulu", "Kreş"]:
    s("isyeri:" + q, type="adworkemployer", q=q, limit=6)
for c in ["family_statuses", "behaviors", "industries", "life_events"]:
    s("kat:" + c, type="adTargetingCategory", **{"class": c}, locale="tr_TR", limit=300)
