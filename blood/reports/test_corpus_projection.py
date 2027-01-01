import unittest
from corpus_projection import field_differences, match_value, projection_lane, projection_summary

class ProjectionTests(unittest.TestCase):
    def test_typed(self):
        self.assertFalse(match_value(True,1))
        self.assertFalse(match_value({"a":[1]},{"a":[1.0]}))
        self.assertTrue(match_value({"b":0,"a":[True]},{"a":[True],"b":0}))
        self.assertFalse(match_value([1,2],[2,1]))
    def test_fields_and_lanes(self):
        for before,after,lane in [
            ({"classes":[1]},{"classes":[2]},"class-emission"),
            ({"hooks":{},"converted":0},{"hooks":{"x":1},"converted":1},"hook-emission"),
            ({"vars":["a"]},{"vars":[]},"metadata-only"),
            ({"classes":[],"settings":0},{"classes":[1],"settings":1},"mixed-projection"),
            ({"a":1},{"a":1},"serialization-only")]:
            p=field_differences(before,after)
            self.assertEqual(projection_lane(p,False),lane)
        self.assertEqual(projection_lane(field_differences({"a":1},{"a":1}),True),"exact")
    def test_add_missing(self):
        self.assertEqual(field_differences({"a":0,"b":1},{"b":2,"c":3}),
                         {"missing_fields":["a"],"additional_fields":["c"],"changed_fields":["b"]})
    def test_inconsistent(self):
        with self.assertRaises(ValueError):projection_lane(field_differences({"a":0},{"a":1}),True)
        with self.assertRaises(ValueError):field_differences([],[])
    def test_summary(self):
        a=field_differences({"classes":[]},{"classes":[1]});a["lane"]=projection_lane(a,False)
        b=field_differences({},{});b["lane"]=projection_lane(b,True)
        self.assertEqual(projection_summary([{"current_projection":a},{"current_projection":b},{}]),
                         {"lanes":{"class-emission":1,"exact":1,"non-report":1},"differing_field_counts":{"classes":1}})
if __name__=="__main__": unittest.main()
