"""Tests on invented rows. No real registry entry appears here."""

import contextlib
import gzip
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import fetch
import replay

OPC = {"id": "id", "sync_key": ["id", "site"]}
COLUMNS = ["id", "site", "name"]
KEV_HEADER = "cveID,product,knownRansomwareCampaignUse"


def final(strategy, *files):
    """Load invented files; return the last score and the stored rows."""
    versions = [(f"v{number}", rows) for number, rows in enumerate(files, start=1)]
    loads, stored = replay.replay(strategy, OPC, COLUMNS, versions)
    last = loads[-1]
    return (last["missing"], last["stale"], last["delisted"]), stored


class StrategyTest(unittest.TestCase):
    def test_repeated_key_keeps_first_or_last_row(self):
        rows = [("1", "a", "x"), ("1", "b", "y")]

        self.assertEqual(final("ignore", rows), ((1, 0, 0), rows[:1]))
        self.assertEqual(final("upsert", rows), ((1, 0, 0), rows[1:]))

    def test_changed_row_is_missing_and_stale_under_ignore(self):
        before = [("1", "a", "x"), ("2", "a", "x")]
        after = [("1", "a", "changed"), ("2", "a", "x")]

        counts, stored = final("ignore", before, after)

        self.assertEqual(counts, (1, 1, 0))
        missing, stale, delisted = counts
        self.assertEqual(len(stored), len(after) - missing + stale + delisted)

    def test_removed_permit_stays_without_a_delete(self):
        before = [("1", "a", "x"), ("2", "a", "x")]
        after = before[:1]

        results = {s: final(s, before, after)[0] for s in replay.STRATEGIES}

        self.assertEqual(
            results,
            {
                "ignore": (0, 0, 1),
                "upsert": (0, 0, 1),
                "sync": (0, 0, 0),
                "snapshot": (0, 0, 0),
            },
        )

    def test_duplicated_source_row_is_lost_by_sync_only(self):
        rows = [("1", "a", "x"), ("1", "a", "x")]

        self.assertEqual(final("sync", rows)[0], (1, 0, 0))
        self.assertEqual(final("snapshot", rows)[0], (0, 0, 0))


class Part2Test(unittest.TestCase):
    """Run fetch.py on a file:// base, then replay.py, in a temp directory."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.data = self.root / "data"
        self.data.mkdir()
        (self.root / "results").mkdir()
        header = (
            "NO_PERMIS,ETABLISSEMENT_APP,ETABLISSEMENT_NO,ETABLISSEMENT_CODE_POSTAL"
        )
        opc = gzip.compress(f"{header}\n1,,10,A\n".encode())
        (self.data / "opc.csv.gz").write_bytes(opc)
        entry = {"file": "opc.csv.gz", "version_date": "2020-01-01"}
        replay.write_json(self.data / "manifest.json", {"opc": [entry]})

        # From version 13: CVE-1 changes ransomware value, CVE-2 and CVE-3 change
        # product, CVE-4 and CVE-5 are gone. CVE-6 never changes.
        old = [f"CVE-{n},p,Unknown" for n in range(1, 7)]
        new = ["CVE-1,p,Known", "CVE-2,q,Unknown", "CVE-3,q,Unknown", old[5]]
        self.files = [[KEV_HEADER, *(old if n < 12 else new)] for n in range(24)]

    def fetch(self):
        lines = []
        for number, rows in enumerate(self.files):
            commit = f"commit{number}"
            date = f"{2020 + number // 12}-{number % 12 + 1:02}-28"
            lines.append(f"{date}T00:00:00Z {commit}\n")
            folder = self.root / "upstream" / commit
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / "known_exploited_vulnerabilities.csv"
            path.write_text("\n".join(rows) + "\n", encoding="utf-8")
        (self.data / "kev-versions.txt").write_text("".join(lines), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            fetch.main((self.root / "upstream").as_uri(), self.root)
        return json.loads((self.data / "manifest.json").read_text("utf-8"))

    def replay(self):
        self.output = io.StringIO()
        with contextlib.redirect_stdout(self.output):
            replay.main(self.root)
        path = self.root / "results" / "analysis.json"
        return json.loads(path.read_text("utf-8"))["kev"]

    def last(self, kev, strategy):
        load = kev["runs"]["all_versions"][strategy][-1]
        return load["missing"], load["stale"], load["delisted"]

    def test_24_files_end_to_end(self):
        self.fetch()

        kev = self.replay()

        self.assertEqual(self.last(kev, "ignore"), (3, 3, 2))
        self.assertEqual(self.last(kev, "upsert"), (0, 0, 2))
        self.assertEqual(self.last(kev, "sync"), (0, 0, 0))
        self.assertEqual(kev["ignore_outdated_ransomware_cves"], 1)
        self.assertEqual(kev["rejected"], [])
        self.assertIn("H0 holds. H1 holds. H2 holds.", self.output.getvalue())

    def test_short_row_rejects_the_file_for_every_strategy(self):
        self.files[12] = [*self.files[12], "CVE-9,p"]
        manifest = self.fetch()

        kev = self.replay()

        self.assertIsNone(manifest["kev"][12]["rows"])
        self.assertEqual(
            kev["rejected"],
            [
                {
                    "version_date": "2021-01-28",
                    "reason": "data row 5 has 2 fields, the header has 3",
                }
            ],
        )
        for loads in kev["runs"]["all_versions"].values():
            self.assertEqual(len(loads), 23)
            self.assertNotIn("2021-01-28", [load["version_date"] for load in loads])
        self.assertEqual(self.last(kev, "ignore"), (3, 3, 2))

    def test_long_field_is_valid(self):
        data = f"cveID,note\nX-1,{'a' * 200_000}\n".encode()
        _, rows = replay.read_csv(data, "cveID")
        self.assertEqual(len(rows[0][1]), 200_000)

    def test_column_absent_from_one_file_is_left_out(self):
        self.files[3] = [row.rsplit(",", 1)[0] for row in self.files[3]]
        self.fetch()

        kev = self.replay()

        self.assertEqual(kev["columns"], ["cveID", "product"])
        self.assertEqual(kev["columns_excluded"], ["knownRansomwareCampaignUse"])
        self.assertIsNone(kev["ignore_outdated_ransomware_cves"])

    def test_h0_failure_stops_without_another_count(self):
        self.fetch()
        real_load = replay.load

        def lossy_load(db, strategy, columns, key, rows):
            kept = rows[1:] if strategy == "snapshot" and "cveID" in columns else rows
            real_load(db, strategy, columns, key, kept)

        with (
            mock.patch.object(replay, "load", lossy_load),
            self.assertRaises(SystemExit) as stopped,
        ):
            self.replay()

        self.assertIn("H0 fails", stopped.exception.code)
        self.assertEqual(self.output.getvalue(), "")
        self.assertFalse((self.root / "results" / "analysis.json").exists())

    def test_partial_kev_set_is_an_error(self):
        manifest = self.fetch()
        manifest["kev"].pop()
        replay.write_json(self.data / "manifest.json", manifest)

        with self.assertRaises(SystemExit):
            self.replay()

    def test_second_fetch_gives_the_same_manifest(self):
        first, second = self.fetch(), self.fetch()

        for entry in first["kev"] + second["kev"]:
            del entry["retrieved_at"]
        self.assertEqual(first, second)
        self.assertEqual(len(second["kev"]), 24)


if __name__ == "__main__":
    unittest.main()
