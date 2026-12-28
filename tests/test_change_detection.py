import unittest
from route_lab.change_detection import compare
def d(i,tag='a',points=None):
    return {'id':i,'geometry':{'coordinates':points or [[0,0],[1,1]]},'properties':{'highway':tag,'osm_node_ids':['1','2']}}
class ChangeTests(unittest.TestCase):
    def test_selection_and_common(self):
        r=compare({'features':[d('1'),d('2')]},{'features':[d('1','b'),d('3')]})
        self.assertEqual(r['added_to_selection'],['3']);self.assertEqual(r['missing_from_selection'],['2']);self.assertEqual(r['common_way_changes'],[{'id':'1','changed_fields':['tags']}])
    def test_geometry(self):
        r=compare({'features':[d('1')]},{'features':[d('1',points=[[0,0],[2,2]])]});self.assertEqual(r['common_way_changes'][0]['changed_fields'],['coordinates'])
    def test_prep_metadata_ignored(self):
        a=d('1');b=d('1');b['properties']['_inside_ward_m']=20
        self.assertEqual(compare({'features':[a]},{'features':[b]})['unchanged_common'],1)
