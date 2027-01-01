import copy
import unittest
from corpus_gate import compare

def fixture():
    r={"input_sha256":"a","files":1,"status":[0,0,0],"current_exact":True,"previous_exact":False,
       "original_converted":3,"current_converted":3,"previous_converted":1,"original_class_files":2,"current_class_files":2,"previous_class_files":1}
    before={"capture_sha256":"x","binary_sha256":{"rust":"r","blood":"a"},"current_exact":1,"rows":[r],"timeouts":[],"duplicate_paths":[],"input_count":1,"replayed":1}
    after=copy.deepcopy(before);after["binary_sha256"]={"rust":"r","previous":"a","blood":"b"}
    after["rows"][0].update(previous_exact=True,previous_converted=3,previous_class_files=2)
    return before,after

class GateTest(unittest.TestCase):
    def test_same(self):
        a,b=fixture();self.assertTrue(compare(a,b)["pass"])
    def test_exact_lost(self):
        a,b=fixture();b["rows"][0]["current_exact"]=False;b["current_exact"]=0
        self.assertIn("prior exact lost",compare(a,b)["regressions"][0]["reasons"])
    def test_class_loss(self):
        a,b=fixture();b["rows"][0]["current_class_files"]=1
        self.assertIn("native class_files count lower",compare(a,b)["regressions"][0]["reasons"])
    def test_convert_loss(self):
        a,b=fixture();b["rows"][0]["current_converted"]=2
        self.assertIn("native converted count lower",compare(a,b)["regressions"][0]["reasons"])
    def test_previous_receipt_values(self):
        a,b=fixture();b["rows"][0]["previous_converted"]=2
        self.assertIn("previous converted count inconsistent",compare(a,b)["regressions"][0]["reasons"])
    def test_exit_mismatch(self):
        a,b=fixture();b["rows"][0]["status"]=[0,0,1]
        self.assertFalse(compare(a,b)["pass"])
    def test_incomplete(self):
        a,b=fixture();b["rows"]=[]
        self.assertFalse(compare(a,b)["pass"])
    def test_digest(self):
        a,b=fixture();b["binary_sha256"]["previous"]="z"
        self.assertFalse(compare(a,b)["pass"])
    def test_timeout(self):
        a,b=fixture();b["timeouts"]=[{"input_sha256":"a"}]
        self.assertFalse(compare(a,b)["pass"])
    def test_duplicate(self):
        a,b=fixture();b["rows"]*=2
        with self.assertRaises(ValueError):compare(a,b)
if __name__=="__main__":unittest.main()
