"""Offline tests for the HAULER ZETE FOOD scraper (no network access)."""

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import scraper  # noqa: E402

# Un job asa cum il returneaza ANOFM (doar campurile folosite).
SAMPLE_JOB = {
    "id": 3451304,
    "created_at": "2026-11-18 20:29:42",
    "job_expiry_date": "2026-12-31",
    "employer_tax_code": "35321755",
    "employer_name": "HAULER ZETE FOOD SRL",
    "occupation": "BUCATAR",
    "address_locality_name": "Harghita > BRADESTI > TARNOVITA",
    "work_regime_id": 1,
    # Campuri personale pe care scraperul NU le citeste niciodata:
    "contact_name": "PAKOT JULIANNA",
    "contact_email": "pakot.julia@gmail.com",
    "contact_phone": "0743894134",
}


class TestCleanLocation(unittest.TestCase):
    def test_anofm_locality_gets_diacritics(self):
        self.assertEqual(
            scraper.clean_location("Harghita > BRADESTI > TARNOVITA"),
            "Târnovița",
        )

    def test_unknown_locality_is_capitalized(self):
        self.assertEqual(
            scraper.clean_location("Dolj > MUNICIPIUL CRAIOVA > CRAIOVA"),
            "Craiova",
        )

    def test_bucharest_sector_becomes_bucuresti(self):
        self.assertEqual(
            scraper.clean_location("Municipiul București > BUCURESTI SECTORUL 3"),
            "București",
        )


class TestConvertWorkmode(unittest.TestCase):
    def test_office_is_on_site(self):
        self.assertEqual(scraper.convert_workmode(1), "on-site")

    def test_office_plus_remote_is_hybrid(self):
        self.assertEqual(scraper.convert_workmode(4), "hybrid")

    def test_home_and_telework_are_remote(self):
        self.assertEqual(scraper.convert_workmode(2), "remote")
        self.assertEqual(scraper.convert_workmode(3), "remote")

    def test_unknown_value_is_none(self):
        self.assertIsNone(scraper.convert_workmode(99))


class TestIsValid(unittest.TestCase):
    def test_fresh_job_of_our_company_is_valid(self):
        self.assertTrue(
            scraper.is_valid(SAMPLE_JOB, today=date(2026, 11, 28))
        )

    def test_expired_job_is_not_valid(self):
        self.assertFalse(
            scraper.is_valid(SAMPLE_JOB, today=date(2027, 1, 1))
        )

    def test_job_older_than_180_days_is_not_valid(self):
        old = dict(SAMPLE_JOB, created_at="2025-01-01 10:00:00",
                   job_expiry_date="2030-12-31")
        self.assertFalse(
            scraper.is_valid(old, today=date(2026, 11, 28))
        )

    def test_job_of_another_company_is_not_valid(self):
        other = dict(SAMPLE_JOB, employer_tax_code="12345678")
        self.assertFalse(
            scraper.is_valid(other, today=date(2026, 11, 28))
        )

    def test_missing_created_at_is_not_valid(self):
        incomplete = dict(SAMPLE_JOB)
        incomplete.pop("created_at")
        self.assertFalse(
            scraper.is_valid(incomplete, today=date(2026, 11, 28))
        )


class TestBuildJob(unittest.TestCase):
    def test_builds_the_peviitor_format(self):
        job = scraper.build_job(SAMPLE_JOB)
        self.assertEqual(
            job["url"], "https://mediere.anofm.ro/app/module/mediere/job/3451304"
        )
        self.assertEqual(job["title"], "BUCATAR")
        self.assertEqual(job["company"], "HAULER ZETE FOOD SRL")
        self.assertEqual(job["cif"], "35321755")
        self.assertEqual(job["location"], ["Târnovița"])
        self.assertEqual(job["workmode"], "on-site")
        self.assertEqual(job["status"], "scraped")

    def test_no_personal_data_is_copied(self):
        job = scraper.build_job(SAMPLE_JOB)
        serialized = repr(job)
        for secret in ("PAKOT", "gmail.com", "0743894134"):
            self.assertNotIn(secret, serialized)

    def test_unknown_workmode_is_left_out(self):
        job = scraper.build_job(dict(SAMPLE_JOB, work_regime_id=99))
        self.assertNotIn("workmode", job)


if __name__ == "__main__":
    unittest.main()
