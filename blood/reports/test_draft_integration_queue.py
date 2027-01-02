import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from draft_integration_queue import make_queue

class DraftQueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.proof=self.root/"blood/tools/port-assistant/proof";self.proof.mkdir(parents=True)
        (self.proof/"test.json").write_text("{}")
        self.ledger=self.root/"blood/reports/function-inventory.tsv";self.ledger.parent.mkdir(parents=True)
        self.header="rust_file\trust_symbol\tstatus\tblood_file\tblood_symbol\tevidence\n"
        self.row="core/a.rs\tf\tpartial\tblood/a.blood\tf\tblood/receipt.json\n"
        self.ledger.write_text(self.header+self.row)
        self.src=self.root/"core/a.rs";self.src.parent.mkdir();self.src.write_text("fn f() {}\nfn g() {}\n")
    def tearDown(self):self.tmp.cleanup()
    def run_queue(self,items):
        with patch("draft_integration_queue.records",return_value=iter(items)):
            return make_queue(self.root,self.proof)
    def item(self,source="fn f() {}",ident="core/a.rs::f"):
        return (ident,source,"test.json","test.json")
    def test_verified_pending(self):
        r=self.run_queue([self.item()]);self.assertEqual(r["pending_draft_count"],1)
    def test_already_tested(self):
        self.ledger.write_text(self.header+self.row.replace("partial","implemented-tested"))
        r=self.run_queue([self.item()]);self.assertEqual(r["already_implemented_tested"],1)
    def test_source_mismatch(self):
        with self.assertRaises(ValueError):self.run_queue([self.item("unknown")])
    def test_source_ambiguous(self):
        self.src.write_text("fn f() {}\nfn f() {}\n")
        with self.assertRaises(ValueError):self.run_queue([self.item()])
    def test_missing_ledger(self):
        with self.assertRaises(ValueError):self.run_queue([self.item(ident="core/a.rs::unknown")])
    def test_conflicting_proof(self):
        with self.assertRaises(ValueError):self.run_queue([self.item(),self.item("fn g() {}")])
    def test_duplicate_ledger(self):
        self.ledger.write_text(self.header+self.row+self.row)
        with self.assertRaises(ValueError):self.run_queue([self.item()])
if __name__=="__main__":unittest.main()
