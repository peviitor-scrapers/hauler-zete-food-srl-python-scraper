#!/usr/bin/env python3
"""Scraper pentru HAULER ZETE FOOD SRL (CIF 35321755) - peviitor.ro.

Sursa: API-ul public ANOFM (mediere.anofm.ro), filtrat dupa CIF-ul firmei.
Firma nu are site propriu si nici pagina de cariere; ANOFM e singura sursa
de joburi verificata pentru acest CIF.

Reguli respectate:
  - numai GET catre sursa;
  - inainte de scraper am verificat pe peviitor ca firma nu are deja joburi
    (`/v1/search/?company=HAULER ZETE FOOD SRL` -> 404 = 0 joburi), deci nu
    dublam si nu suprascriem joburile unui alt scraper (ex. importatorul ANOFM);
  - GDPR: nu colectam si nu salvam contact_name / contact_email / contact_phone;
  - incarcam doar joburile create in ultimele 180 de zile si neexpirate.

Rulare:
    python scraper.py            # dry run, nimic nu se trimite
    python scraper.py --upload   # trimite joburile catre peviitor
"""

import json
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone

CIF = "35321755"
COMPANY = "HAULER ZETE FOOD SRL"
API_URL = (
    "https://mediere.anofm.ro/api/entity/vw_public_job_posting"
    "?rowCount=100&employer_tax_code=" + CIF
)
JOB_URL = "https://mediere.anofm.ro/app/module/mediere/job/"
UPLOAD_URL = "https://api.peviitor.ro/v1/scraper/jobs/upload/"
USER_AGENT = "peviitor-volunteer-check"
FRESH_DAYS = 180

# ANOFM scrie localitatile cu majuscule, fara diacritice.
LOCALITY_FIXES = {
    "TARNOVITA": "Târnovița",
    "TÂRNOVIŢA": "Târnovița",
    "BRADESTI": "Brădești",
    "BRĂDEŞTI": "Brădești",
    "BUCURESTI": "București",
    "IASI": "Iași",
    "CRAIOVA": "Craiova",
}

# ANOFM work_regime_id -> peviitor workmode
WORKMODE_BY_REGIME = {
    1: "on-site",  # Sediu
    2: "remote",   # La domiciliu
    3: "remote",   # Telemuncă
    4: "hybrid",   # Hibrid - sediu + telemuncă
    5: "hybrid",   # Hibrid - sediu + la domiciliu
    6: "remote",   # Hibrid - telemuncă + la domiciliu (fara zile la birou)
}


def fetch_anofm_jobs():
    """Descarca joburile firmei din API-ul public ANOFM."""
    request = urllib.request.Request(API_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data.get("rows", [])


def clean_location(raw_location):
    """'Harghita > BRADESTI > TARNOVITA' -> 'Târnovița'."""
    locality = (raw_location or "").split(" > ")[-1].strip()
    if locality.startswith("BUCURESTI"):
        return "București"
    return LOCALITY_FIXES.get(locality, locality.title())


def convert_workmode(work_regime_id):
    """Regimul de munca ANOFM -> workmode peviitor (sau None daca e necunoscut)."""
    return WORKMODE_BY_REGIME.get(work_regime_id)


def is_fresh(anofm_job, today=None):
    """Jobul trebuie sa fie creat in ultimele 180 de zile si neexpirat."""
    today = today or date.today()
    created = (anofm_job.get("created_at") or "")[:10]
    try:
        created_date = date.fromisoformat(created)
    except ValueError:
        return False
    if not (timedelta(days=0) <= today - created_date <= timedelta(days=FRESH_DAYS)):
        return False
    expiry = anofm_job.get("job_expiry_date")
    if expiry:
        try:
            if date.fromisoformat(expiry) < today:
                return False
        except ValueError:
            return False
    return True


def is_valid(anofm_job, today=None):
    """Pastreaza doar joburile firmei, proaspete si neexpirate."""
    if anofm_job.get("employer_tax_code") != CIF:
        return False
    return is_fresh(anofm_job, today)


def build_job(anofm_job):
    """Converteste un job ANOFM in formatul peviitor (fara date personale)."""
    job = {
        "url": JOB_URL + str(anofm_job["id"]),
        "title": anofm_job["occupation"],
        "company": COMPANY,
        "cif": CIF,
        "location": [clean_location(anofm_job.get("address_locality_name"))],
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "scraped",
    }
    workmode = convert_workmode(anofm_job.get("work_regime_id"))
    if workmode:
        job["workmode"] = workmode
    return job


def upload(jobs):
    """Trimite joburile catre peviitor si intoarce raspunsul API-ului."""
    body = json.dumps(jobs, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        UPLOAD_URL,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8")


def main():
    anofm_jobs = fetch_anofm_jobs()
    peviitor_jobs = []
    skipped = 0
    for anofm_job in anofm_jobs:
        if is_valid(anofm_job):
            peviitor_jobs.append(build_job(anofm_job))
        else:
            skipped += 1

    print(f"Sursa: {API_URL}")
    print(f"Joburi ANOFM pentru CIF {CIF}: {len(anofm_jobs)}")
    print(f"Valide (<= {FRESH_DAYS} zile, neexpirate): {len(peviitor_jobs)} | Ignorate: {skipped}")
    print("\nJSON pentru peviitor:")
    print(json.dumps(peviitor_jobs, indent=2, ensure_ascii=False))

    if "--upload" in sys.argv:
        if peviitor_jobs:
            print("Uploading...")
            print(upload(peviitor_jobs))
        else:
            print("No valid jobs - nothing to upload.")
    else:
        print("DRY RUN - nothing was sent. Run with --upload to send the jobs.")


if __name__ == "__main__":
    main()
