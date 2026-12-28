import unittest
import tempfile
from pathlib import Path
import json
from route_lab.audit import audit, coordinate, distance_m
from route_lab.io import read_network
from route_lab.cli import main
from route_lab.export import export_bundle
A=[105.8,21.0]; B=[105.801,21.0]; C=[105.802,21.0]; D=[105.801,21.001]

def feature(fid,pts,**tags):
    return {"type":"Feature","id":fid,"geometry":{"type":"LineString","coordinates":pts},"properties":{"highway":"residential",**tags}}

def fc(*fs): return {"type":"FeatureCollection","features":list(fs)}
def codes(r): return {i["code"] for i in r["issues"]}

class AuditTest(unittest.TestCase):
    def test_distance(self): self.assertAlmostEqual(distance_m((0,0),(0,1)),111195,delta=2)
    def test_bad_coordinate(self):
        for p in ([181,20],[105,91],[True,20],[float("nan"),20],[1]):
            with self.subTest(p=p), self.assertRaises(ValueError): coordinate(p)
    def test_invalid_document(self):
        with self.assertRaises(ValueError): audit({"type":"Point"})
    def test_empty_network(self): self.assertIn("empty_network",codes(audit(fc())))
    def test_threshold(self):
        for key in ("endpoint_tolerance_m","max_gap_m","route_snap_m"):
            with self.assertRaises(ValueError): audit(fc(),**{key:0})
    def test_duplicate_id(self): self.assertIn("duplicate_id",codes(audit(fc(feature("a",[A,B]),feature("a",[B,C])))))
    def test_duplicate_geometry(self): self.assertIn("duplicate_geometry",codes(audit(fc(feature("a",[A,B]),feature("b",[B,A])))))
    def test_duplicate_vertex_and_gap(self):
        r=audit(fc(feature("a",[A,A,[105.9,21]])))
        self.assertTrue({"duplicate_vertex","long_vertex_gap"}.issubset(codes(r)))
    def test_zero_length_not_valid(self):
        r=audit(fc(feature("a",[A,A])))
        self.assertEqual(r["valid_lines"],0);self.assertIn("zero_length",codes(r))
    def test_bad_projection(self): self.assertIn("invalid_coordinates",codes(audit(fc(feature("a",[[500000,2300000],A])))))
    def test_multiline(self):
        f=feature("m",[A,B]);f["geometry"]={"type":"MultiLineString","coordinates":[[A,B],[B,C]]}
        r=audit(fc(f));self.assertEqual(r["valid_lines"],2);self.assertEqual(r["graph"]["weak_components"],1)
    def test_connected(self):
        r=audit(fc(feature("a",[A,B]),feature("b",[B,C])))
        self.assertEqual(r["graph"]["weak_components"],1);self.assertEqual(r["issue_counts"]["unmatched_endpoint"],2)
    def test_T_junction(self):
        r=audit(fc(feature("a",[A,C]),feature("b",[B,D])))
        self.assertIn("junction_without_shared_node",codes(r));self.assertEqual(r["graph"]["weak_components"],2)
    def test_explicit_T_junction(self):
        r=audit(fc(feature("a",[A,B,C]),feature("b",[B,D])))
        self.assertNotIn("junction_without_shared_node",codes(r));self.assertEqual(r["graph"]["weak_components"],1)
    def test_near_miss(self):
        r=audit(fc(feature("a",[A,C]),feature("b",[[105.801,21.00001],D])))
        self.assertIn("near_miss_endpoint",codes(r))
    def test_grade_separation(self):
        r=audit(fc(feature("a",[A,C]),feature("bridge",[[105.801,20.999],[105.801,21.001]],bridge="yes",layer="1")))
        self.assertNotIn("junction_without_shared_node",codes(r));self.assertEqual(r["graph"]["weak_components"],2)
    def test_osm_shared_node_across_layers(self):
        r=audit(fc(feature("a",[A,B],osm_node_ids=["1","2"]),feature("bridge",[B,D],osm_node_ids=["2","3"],bridge="yes",layer="1")))
        self.assertEqual(r["graph"]["weak_components"],1)
    def test_osm_distinct_nodes_at_same_coord(self):
        r=audit(fc(feature("a",[A,B],osm_node_ids=["1","2"]),feature("b",[B,D],osm_node_ids=["3","4"])))
        self.assertIn("junction_without_shared_node",codes(r));self.assertEqual(r["graph"]["weak_components"],2)
    def test_inconsistent_osm_id(self):
        r=audit(fc(feature("a",[A,B],osm_node_ids=["1","2"]),feature("b",[C,D],osm_node_ids=["2","3"])))
        self.assertIn("inconsistent_node_coordinates",codes(r));self.assertEqual(r["valid_lines"],1)
    def test_self_intersection(self):
        r=audit(fc(feature("a",[A,[105.802,21.001],[105.8,21.001],C])))
        self.assertIn("self_intersection",codes(r))
    def test_self_overlap(self): self.assertIn("self_overlap",codes(audit(fc(feature("a",[A,B,A])))))
    def test_overlap(self): self.assertIn("overlapping_segments",codes(audit(fc(feature("a",[A,C]),feature("b",[A,B])))))
    def test_disconnected_loops(self):
        r=audit(fc(feature("a",[A,B,D,A]),feature("b",[[105.81,21],[105.811,21],[105.811,21.001],[105.81,21]])))
        self.assertIn("disconnected_component",codes(r))
    def test_oneway(self):
        r=audit(fc(feature("a",[A,B],oneway="yes")),route_cases=[{"start":A,"end":B,"expect":"reachable"},{"start":B,"end":A,"expect":"unreachable"}])
        self.assertTrue(all(x["passed"] for x in r["route_tests"]))
    def test_reverse_oneway(self):
        r=audit(fc(feature("a",[A,B],oneway="-1")),route_cases=[{"start":B,"end":A,"expect":"reachable"},{"start":A,"end":B,"expect":"unreachable"}])
        self.assertTrue(all(x["passed"] for x in r["route_tests"]))
    def test_roundabout(self):
        r=audit(fc(feature("a",[A,B],junction="roundabout")))
        self.assertEqual(r["graph"]["directed_edges"],1)
    def test_private_access(self):
        r=audit(fc(feature("a",[A,B],access="private")))
        self.assertEqual(r["graph"]["nodes"],0)
    def test_mode_specific_access(self):
        r=audit(fc(feature("a",[A,B],access="private",motorcar="yes")))
        self.assertEqual(r["graph"]["directed_edges"],2)
    def test_conditional_excluded(self):
        r=audit(fc(feature("a",[A,B],**{"access:conditional":"no @ (Mo-Fr)"})))
        self.assertEqual(r["graph"]["nodes"],0);self.assertIn("conditional_tags_unsupported",codes(r))
    def test_failed_route(self):
        r=audit(fc(feature("a",[A,B],oneway="yes")),route_cases=[{"start":B,"end":A,"expect":"reachable"}])
        self.assertIn("route_expectation_failed",codes(r));self.assertGreater(r["error_count"],0)
    def test_bbox(self): self.assertIn("outside_study_envelope",codes(audit(fc(feature("a",[[104,21],[104.001,21]])))))
    def test_boundary_with_hole(self):
        boundary={"type":"Polygon","coordinates":[[[105.79,20.99],[105.82,20.99],[105.82,21.02],[105.79,21.02],[105.79,20.99]],[[105.8005,20.9995],[105.8015,20.9995],[105.8015,21.0005],[105.8005,21.0005],[105.8005,20.9995]]]}
        self.assertIn("outside_boundary",codes(audit(fc(feature("a",[A,B])),boundary=boundary)))
    def test_boundary_inclusive(self):
        boundary={"type":"Polygon","coordinates":[[[105.8,21],[105.81,21],[105.81,21.01],[105.8,21.01],[105.8,21]]]}
        self.assertNotIn("outside_boundary",codes(audit(fc(feature("a",[A,B])),boundary=boundary)))
    def test_boundary_invalid(self):
        with self.assertRaises(ValueError): audit(fc(),boundary={"type":"Polygon","coordinates":[[A,B,D,A,C]]})
    def test_osm_xml(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"test.osm"
            p.write_text('<osm version="0.6"><node id="1" lat="21" lon="105.8"/><node id="2" lat="21" lon="105.801"/><way id="3"><nd ref="1"/><nd ref="2"/><tag k="highway" v="residential"/></way><way id="4"><nd ref="1"/><nd ref="5"/><tag k="highway" v="service"/></way><relation id="7"><tag k="type" v="restriction"/></relation></osm>')
            r=audit(read_network(p))
            self.assertEqual(r["valid_lines"],1)
            self.assertTrue({"missing_osm_nodes","unsupported_turn_restrictions"}.issubset(codes(r)))
    def test_export_and_html_escape(self):
        with tempfile.TemporaryDirectory() as t:
            r=audit(fc(feature("</script><script>alert(1)</script>",[A,B],maxspeed="fast")))
            export_bundle(r,t);p=Path(t)
            self.assertEqual(set(x.name for x in p.iterdir()),{"report.json","network.geojson","issues.geojson","issues.csv","routes.geojson","dashboard.html"})
            self.assertNotIn("</script><script>alert(1)</script>",(p/"dashboard.html").read_text())
            self.assertEqual(json.loads((p/"issues.geojson").read_text())["type"],"FeatureCollection")
    def test_cli_output(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);inp=p/"input.geojson";inp.write_text(json.dumps(fc(feature("a",[A,B]))))
            self.assertEqual(main([str(inp),"--output",str(p/"new"/"report.json"),"--out-dir",str(p/"bundle")]),0)
            self.assertTrue((p/"new"/"report.json").exists())

if __name__=="__main__": unittest.main()
