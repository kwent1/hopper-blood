import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from stock_artifact_inventory import COMMON, inspect

class StockInventoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"x.hmod"
    def tearDown(self):self.tmp.cleanup()
    def archive(self,add=(),remove=(),schema=1,entries=None):
        names=COMMON|{"horizon-mod.toml","Cargo.lock"}|set(add)
        names-=set(remove)
        with zipfile.ZipFile(self.path,"w") as z:
            for n in sorted(names):
                z.writestr(n,json.dumps({"schema":schema,"made_for":"a"*40,
                                          "entries":entries if entries is not None else [{"id":"hook:client_tick_post"}]}) if n=="uses.json" else "fixture")
        return hashlib.sha256(self.path.read_bytes()).hexdigest()
    def test_valid(self):
        r=inspect(self.path,self.archive());self.assertEqual(r["stock_schema"],1)
    def test_wrong_readme_hash(self):
        self.archive()
        with self.assertRaisesRegex(ValueError,"hash absent"):inspect(self.path,"wrong")
    def test_binary_member(self):
        h=self.archive(add=["payload.wasm"])
        with self.assertRaisesRegex(ValueError,"member list"):inspect(self.path,h)
    def test_missing_source(self):
        h=self.archive(remove=["src/lib.rs"])
        with self.assertRaisesRegex(ValueError,"member list"):inspect(self.path,h)
    def test_schema(self):
        h=self.archive(schema=3)
        with self.assertRaisesRegex(ValueError,"schema mismatch"):inspect(self.path,h)
    def test_duplicate_use(self):
        h=self.archive(entries=[{"id":"a"},{"id":"a"}])
        with self.assertRaisesRegex(ValueError,"duplicate stock use"):inspect(self.path,h)

if __name__=="__main__":unittest.main()
