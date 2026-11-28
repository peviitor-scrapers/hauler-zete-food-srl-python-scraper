# HAULER ZETE FOOD SRL — scraper Python

Scraper pentru joburile publicate de **HAULER ZETE FOOD SRL** (CIF **35321755**)
pe [peviitor.ro](https://peviitor.ro).

## Sursă

Firma nu are site propriu sau pagină de cariere. Sursa verificată este API-ul
public ANOFM (`mediere.anofm.ro`), filtrat după CIF:

```
https://mediere.anofm.ro/api/entity/vw_public_job_posting?rowCount=100&employer_tax_code=35321755
```

Fiecare job primește URL-ul oficial ANOFM:
`https://mediere.anofm.ro/app/module/mediere/job/<id>` (verificat HTTP 200).

## Verificare anti-dublare (înainte de scraper)

| Verificare | Rezultat |
|---|---|
| `GET /v1/firme/company/?cif=35321755` | firmă activă, fără `scraperFile`, `lastScraped 2026-07-23` |
| `GET /v1/search/?company=HAULER ZETE FOOD SRL&page=1&rows=100` | **404 → 0 joburi** în peviitor |
| Test de control (`company=CONTINENTAL HOTELS SA`) | 8 joburi → filtrul funcționează |

Deci nu există joburi de dublat sau suprascris (nici de la importatorul general ANOFM).

## Reguli aplicate

* Numai cereri `GET` către sursă.
* **GDPR:** nu citim și nu salvăm `contact_name`, `contact_email`, `contact_phone`
  (API-ul le conține, dar scraperul folosește doar câmpurile de job).
* Încarcă doar joburile create în ultimii **180 de zile** și neexpirate.
* Dry-run implicit; uploadul se face doar cu `--upload`.

## Rulare

```bash
python -m unittest discover -s tests -v
python scraper.py            # dry run
python scraper.py --upload   # trimite la peviitor
```

Workflow-ul GitHub rulează zilnic, cu teste și apoi `--upload`.

## Detalii

* Sediul ANAF: Sat Târnovița, Com. Brădești, Harghita.
* Localitatea din ANOFM (`TARNOVITA`) este corectată la `Târnovița`.
* `work_regime_id` este mapat la `on-site` / `hybrid` / `remote`.
