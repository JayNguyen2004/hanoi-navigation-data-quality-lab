import unittest
from route_lab.advanced import NavigationGraph,PatternRules
from route_lab.profiles import conditional_value,condition_matches,parse_time,allowed_way,direction_for,restriction_value,barrier_allowed
T=parse_time('2026-12-28T08:00:00+07:00')
N=parse_time('2026-12-28T12:00:00+07:00')
P={'a':(105.85,21.01),'b':(105.851,21.01),'c':(105.852,21.01),'d':(105.851,21.011),'e':(105.852,21.011),'f':(105.853,21.01)}
def way(i,ns,**tags):
    return {'id':'way/'+i,'properties':{'highway':'residential','osm_node_ids':list(ns),**tags},
            'geometry':{'type':'LineString','coordinates':[P[n] for n in ns]}}
def rel(fr,via,to,value,**tags):
    tp='node' if len(via)==1 and via[0] in P else 'way'
    return {'id':'r','tags':{'type':'restriction','restriction':value,**tags},
            'members':[{'type':'way','ref':i,'role':'from'} for i in fr]+[{'type':tp,'ref':i,'role':'via'} for i in via]+[{'type':'way','ref':i,'role':'to'} for i in to]}
def graph(ways,rs=(),mode='motorcar',time=T,nt=None):
    return NavigationGraph({'features':ways},{'restrictions':rs,'node_tags':nt or {}},mode,time)
class Profiles(unittest.TestCase):
    def test_schedule_morning(self):self.assertEqual(conditional_value('no @ (06:00-09:00,16:00-19:30)',T),'no')
    def test_schedule_midday(self):self.assertIsNone(conditional_value('no @ (06:00-09:00,16:00-19:30)',N))
    def test_weekday(self):self.assertTrue(condition_matches('(Mo-Fr 06:00-09:00)',T))
    def test_weekend(self):self.assertFalse(condition_matches('(Fr 19:00-23:59; Sa-Su 00:00-23:59)',T))
    def test_midnight(self):self.assertTrue(condition_matches('(Su 22:00-02:00)',parse_time('2026-12-28T01:00:00+07:00')))
    def test_24_hour(self):self.assertTrue(condition_matches('(Mo 00:00-24:00)',T))
    def test_unsupported(self):
        with self.assertRaises(ValueError):conditional_value('no @ (PH)',T)
    def test_invalid_time(self):
        with self.assertRaises(ValueError):parse_time('2026-12-28T08:00:00')
    def test_access_specific_priority(self):self.assertTrue(allowed_way({'highway':'residential','access':'no','motorcycle':'yes'},'motorcycle',T)[0])
    def test_conditional_access(self):
        tags={'highway':'residential','motorcar:conditional':'no @ (06:00-09:00)'}
        self.assertFalse(allowed_way(tags,'motorcar',T)[0]);self.assertTrue(allowed_way(tags,'motorcar',N)[0]);self.assertTrue(allowed_way(tags,'motorcycle',T)[0])
    def test_unsupported_access_condition(self):self.assertEqual(allowed_way({'highway':'residential','access:conditional':'no @ (PH)'},'foot',T)[1],'unsupported_access_condition')
    def test_unrelated_conditional_tags(self):self.assertTrue(allowed_way({'highway':'residential','parking:right:restriction:conditional':'no_parking @ (PH)'},'motorcar',T)[0])
    def test_foot_oneway(self):self.assertEqual(direction_for({'oneway':'yes'},'foot',T),0)
    def test_motorcycle_override(self):self.assertEqual(direction_for({'oneway':'yes','oneway:motorcycle':'no'},'motorcycle',T),0)
    def test_foot_override(self):self.assertEqual(direction_for({'oneway:foot':'-1'},'foot',T),-1)
    def test_barrier(self):self.assertFalse(barrier_allowed({'barrier':'bollard'},'motorcar',T));self.assertTrue(barrier_allowed({'barrier':'bollard'},'foot',T))
    def test_barrier_override(self):self.assertTrue(barrier_allowed({'barrier':'gate','motorcar':'yes'},'motorcar',T))
    def test_restriction_except(self):self.assertEqual(restriction_value({'restriction':'no_left_turn','except':'bicycle;motorcycle'},'motorcycle',T)[0],'excepted')
    def test_restriction_mode_specific(self):self.assertEqual(restriction_value({'restriction:motorcycle':'no_left_turn'},'motorcar',T)[0],'not_applicable')
    def test_generic_foot(self):self.assertEqual(restriction_value({'restriction':'no_left_turn'},'foot',T)[0],'not_applicable')
class Graph(unittest.TestCase):
    def setUp(self):self.ws=[way('ab','ab',oneway='yes'),way('bc','bc',oneway='yes'),way('bd','bd',oneway='yes'),way('de','de',oneway='yes'),way('ec','ec',oneway='yes')]
    def test_dijkstra_astar(self):
        g=graph(self.ws);a=g.route('a','c');b=g.route('a','c','dijkstra');self.assertEqual(a['distance_m'],b['distance_m']);self.assertEqual(a['way_ids'],['ab','bc'])
    def test_no_left_detour(self):
        g=graph(self.ws,[rel(['ab'],['b'],['bc'],'no_left_turn')])
        self.assertEqual(g.route('a','c')['way_ids'],['ab','bd','de','ec']);self.assertEqual(g.restriction_report[0]['status'],'enforced')
    def test_only_detour(self):
        g=graph(self.ws,[rel(['ab'],['b'],['bd'],'only_right_turn')]);self.assertEqual(g.route('a','c')['way_ids'],['ab','bd','de','ec'])
    def test_only_dead_end(self):
        rs=rel(['ab'],['b'],['bc'],'only_right_turn')
        g=graph([self.ws[0],way('bc','cb',oneway='yes'),self.ws[2]], [rs])
        self.assertEqual(g.route('a','d')['status'],'unreachable');self.assertEqual(g.restriction_report[0]['status'],'enforced_only_no_exit')
    def test_via_way(self):
        w=[way('ab','ab',oneway='yes'),way('bde','bde',oneway='yes'),way('ec','ec',oneway='yes'),way('bc','bc',oneway='yes')]
        g=graph(w,[rel(['ab'],['bde'],['ec'],'no_left_turn')])
        self.assertEqual(g.route('a','c')['way_ids'],['ab','bc']);self.assertEqual(g.restriction_report[0]['pattern_count'],1)
        self.assertEqual(g.route('b','c')['status'],'reachable')
    def test_via_way_only(self):
        w=[way('ab','ab',oneway='yes'),way('bde','bde',oneway='yes'),way('ec','ec',oneway='yes'),way('bc','bc',oneway='yes')]
        g=graph(w,[rel(['ab'],['bde'],['ec'],'only_right_turn')])
        self.assertEqual(g.route('a','c')['way_ids'],['ab','bde','bde','ec'])
    def test_multiple_via(self):
        w=[way('ab','ab',oneway='yes'),way('bd','bd',oneway='yes'),way('de','de',oneway='yes'),way('ec','ec',oneway='yes')]
        g=graph(w,[rel(['ab'],['bd','de'],['ec'],'no_left_turn')])
        self.assertEqual(g.route('a','c')['status'],'unreachable')
    def test_uturn_same_way_not_straight(self):
        w=[way('abc','abc')]
        g=graph(w,[rel(['abc'],['b'],['abc'],'no_u_turn')])
        self.assertEqual(g.route('a','c')['way_ids'],['abc','abc'])
        self.assertEqual(g.restriction_report[0]['pattern_count'],2)
    def test_exception(self):
        g=graph(self.ws,[rel(['ab'],['b'],['bc'],'no_left_turn',**{'except':'motorcycle'})],mode='motorcycle')
        self.assertEqual(g.route('a','c')['way_ids'],['ab','bc'])
    def test_conditional_active_and_inactive(self):
        r=rel(['ab'],['b'],['bc'],'no_left_turn');r['tags'].pop('restriction');r['tags']['restriction:conditional']='no_left_turn @ (06:00-09:00)'
        self.assertEqual(graph(self.ws,[r],time=T).route('a','c')['way_ids'],['ab','bd','de','ec'])
        self.assertEqual(graph(self.ws,[r],time=N).route('a','c')['way_ids'],['ab','bc'])
    def test_missing_members(self):
        g=graph(self.ws,[rel(['ab'],['b'],['missing'],'no_right_turn')]);self.assertEqual(g.restriction_report[0]['status'],'outside_scope_or_missing_members')
    def test_malformed(self):
        g=graph(self.ws,[rel(['ab'],[],['bc'],'no_right_turn')]);self.assertEqual(g.restriction_report[0]['status'],'malformed_members')
    def test_invalid_connectivity(self):
        g=graph(self.ws,[rel(['ab'],['e'],['bc'],'no_right_turn')]);self.assertEqual(g.restriction_report[0]['status'],'invalid_member_connectivity')
    def test_barrier_route(self):self.assertEqual(graph(self.ws,nt={'b':{'barrier':'gate'}}).route('a','c')['status'],'unsnapped')
    def test_reverse_oneway(self):self.assertEqual(graph([way('ab','ab',oneway='-1')]).route('b','a')['status'],'reachable')
    def test_reverse_oneway_block(self):self.assertEqual(graph([way('ab','ab',oneway='-1')]).route('a','b')['status'],'unreachable')
    def test_start_end_same(self):self.assertEqual(graph(self.ws).route('a','a')['distance_m'],0)
    def test_distinct_node_ids(self):
        g=graph(self.ws);self.assertEqual(g.route('x','a')['status'],'unsnapped')
    def test_nearest(self):
        g=graph(self.ws);self.assertEqual(g.nearest(P['a'])[0],'a')
    def test_different_components(self):
        g=graph([way('ab','ab'),way('ef','ef')]);self.assertEqual(g.route('a','e')['reason'],'different_weak_components')
    def test_no_auto_connect_crossing(self):self.assertEqual(len(graph([way('ac','ac'),way('bd','bd')]).component_sizes),2)
    def test_only_pattern_blocks_partial_path_exit(self):
        p=PatternRules();p.add('x',[(1,2,3),(1,2,4)],True);a=p.step((),1);self.assertIsNone(p.step(a,5));a=p.step(a,2);self.assertIsNotNone(p.step(a,4))
    def test_overlapping_pattern_prefix(self):
        p=PatternRules();p.add('a',[(1,2,3)],False);p.add('b',[(2,4)],False);a=p.step((),1);a=p.step(a,2);self.assertIsNone(p.step(a,3));self.assertIsNone(p.step(a,4));self.assertIsNotNone(p.step(a,5))
if __name__=='__main__':unittest.main()
