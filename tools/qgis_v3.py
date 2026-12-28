"""Native QGIS review of actual v3 exports; headless capture and portable QGZ."""
import argparse,json
from pathlib import Path
from qgis.core import (Qgis,QgsApplication,QgsProject,QgsVectorLayer,QgsCoordinateReferenceSystem,QgsMapSettings,
    QgsMapRendererParallelJob,QgsLineSymbol,QgsMarkerSymbol,QgsFillSymbol,QgsSingleSymbolRenderer,QgsReferencedRectangle,
    QgsCoordinateTransform,QgsPointXY)
from qgis.PyQt.QtGui import QColor,QPixmap,QPainter,QPen,QFont
from qgis.PyQt.QtCore import Qt,QSize
from qgis.PyQt.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFrame,QLabel,QComboBox,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView)
from qgis_review import STYLE,box,make_label,table,rule_renderer,line_symbol,point_symbol

ROOT=Path(__file__).resolve().parents[1];D=ROOT/'data/hai-ba-trung-buffer';R=ROOT/'results/v3'
def load(p):return json.loads(p.read_text())
class Review(QWidget):
    def __init__(self,mode='motorcar',slot='midday',case='SW-SE-05',scope='buffer'):
        super().__init__();self.r=load(R/'summary.json');self.graphs=load(R/'graph_summaries.json')
        import csv
        self.rows=list(csv.DictReader((R/'route_results.csv').open(encoding='utf-8-sig')))
        self.routes_raw=load(R/'named_routes.geojson')['features']
        self.project=QgsProject.instance();self.project.clear()
        self.network=self.layer(D/'buffer_roads.geojson','Context highway lines (OSM)')
        self.ward=self.layer(D/'boundary.geojson','OSM ward research boundary')
        self.buffer=self.layer(D/'buffer.geojson','450 m projected research buffer')
        self.issues=self.layer(R/'issues.geojson','Triage candidates')
        self.routes=self.layer(R/'named_routes.geojson','Named computed routes')
        self.network.setRenderer(rule_renderer([
            ('"_inside_ward_m" > 0 AND "highway" IN (\'primary\',\'secondary\',\'tertiary\')','Ward major roads',line_symbol('#66879a',.55)),
            ('"_inside_ward_m" > 0 AND "highway" NOT IN (\'primary\',\'secondary\',\'tertiary\')','Ward local / paths',line_symbol('#a0b3be',.31)),
            ('"_inside_ward_m" <= 0','Context roads',line_symbol('#c5d0d6',.26))]))
        for l,fill,stroke in [(self.ward,'#fcfeff','#4e7289'),(self.buffer,'#edf3f6','#b5c5ce')]:
            l.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color':fill,'outline_color':stroke,'outline_style':'dash','outline_width':'.42'})))
        self.issues.setRenderer(QgsSingleSymbolRenderer(point_symbol('#d29423',2.8)))
        self.routes.setRenderer(QgsSingleSymbolRenderer(line_symbol('#008778',1.25)))
        self.crs=QgsCoordinateReferenceSystem('EPSG:32648');self.project.setCrs(self.crs)
        md=self.project.metadata();md.setTitle('Hanoi Navigation Data Quality Lab v3 — © OpenStreetMap contributors');md.setAbstract('Data © OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright. Research only.');self.project.setMetadata(md)
        self.layers=[self.issues,self.routes,self.network,self.ward,self.buffer]
        tree=self.project.layerTreeRoot();tree.setHasCustomLayerOrder(True);tree.setCustomLayerOrder(self.layers)
        self.setWindowTitle('Hanoi Navigation Data Quality Lab · Real GIS review');self.resize(1640,1010);self.setStyleSheet(STYLE)
        layout=QVBoxLayout(self);layout.setContentsMargins(16,16,16,16);layout.setSpacing(11)
        banner=QFrame();banner.setObjectName('banner');bl=QVBoxLayout(banner);bl.setContentsMargins(18,12,18,12)
        bl.addWidget(make_label('Hanoi Navigation Data Quality Lab  |  v3.0','title'));bl.addWidget(make_label('NATIVE QGIS '+Qgis.QGIS_VERSION+'  ·  HAI BA TRUNG WARD  ·  REAL OSM / BUFFERED GRAPH','subtitle'));layout.addWidget(banner)
        row=QHBoxLayout()
        for label,value in [('Ward area',f"{self.r['data']['ward_area_km2']:.2f} km²"),('Context ways',f"{self.r['qa']['audited_context_ways']:,}"),('Ward QA candidates',f"{self.r['qa']['ward_candidate_records']:,}"),('Algorithm agreement',f"{self.r['algorithm_agreement']} / {self.r['algorithm_pairs']}"),('OSM snapshot','28 Dec 2026')]:
            f,l=box();l.addWidget(make_label(label,'metricLabel'));l.addWidget(make_label(value,'metric'));row.addWidget(f,1)
        layout.addLayout(row)
        body=QHBoxLayout();left,ll=box();head=QHBoxLayout();head.addWidget(make_label('Actual road network and route','section'));head.addStretch()
        self.mode=QComboBox();self.mode.addItems(['motorcar','motorcycle','foot']);self.mode.setCurrentText(mode)
        self.slot=QComboBox();self.slot.addItems(['morning','midday']);self.slot.setCurrentText(slot)
        self.case=QComboBox();self.case.addItems(['WE-01','EW-02','NS-03','SN-04','SW-SE-05']);self.case.setCurrentText(case)
        self.scope=QComboBox();self.scope.addItems(['ward','buffer']);self.scope.setCurrentText(scope)
        self.filter=QComboBox();self.filter.addItems(['Topology review','All ward candidates','Hide issues'])
        for widget in [self.mode,self.slot,self.case,self.scope,self.filter]:head.addWidget(widget)
        ll.addLayout(head);self.map=QLabel();self.map.setFixedSize(980,648);ll.addWidget(self.map,0,Qt.AlignHCenter)
        leg=QHBoxLayout()
        for txt,color in [('━━ Ward roads','#66879a'),('━━ Context roads','#a0b3be'),('━━ Model route','#008778'),('● Candidate point','#d29423'),('A / B  Endpoints','#45677c')]:
            lab=make_label(txt);lab.setStyleSheet('color:'+color+';font-weight:600;');leg.addWidget(lab)
        leg.addStretch();ll.addLayout(leg)
        self.map_note=make_label('','muted');self.map_note.setWordWrap(True);ll.addWidget(self.map_note);body.addWidget(left)
        right,rl=box();right.setMinimumWidth(550);rl.addWidget(make_label('Route outcomes · same five named pairs','section'))
        self.table_slot=QVBoxLayout();rl.addLayout(self.table_slot)
        self.status=make_label('','section');self.status.setWordWrap(True);rl.addWidget(self.status)
        self.graph_note=make_label('','muted');self.graph_note.setWordWrap(True);rl.addWidget(self.graph_note)
        rl.addWidget(make_label('Ward candidate triage','section'))
        pri=self.r['qa']['ward_priority_counts']
        rl.addWidget(table(['Priority','Count'],[['Topology / geometry review',pri.get('topology_review',0)],['Low-priority unmatched endpoint',pri.get('low_priority_endpoint',0)],['Tagged endpoint / barrier',pri.get('tagged_endpoint',0)]],[0,70]))
        note=make_label('Fixed local-time scenarios; conditional restrictions use a limited parser. Missing members, unsupported conditions and access assumptions remain. No live-navigation claims.','muted');note.setWordWrap(True);rl.addWidget(note)
        rl.addStretch();body.addWidget(right,1);layout.addLayout(body,1)
        layout.addWidget(make_label('© OpenStreetMap contributors  ·  ODbL 1.0  ·  openstreetmap.org/copyright  ·  Snapshot 2026-12-28 05:47:51 UTC  ·  EPSG:32648','muted'))
        for w in [self.mode,self.slot,self.case,self.scope,self.filter]:w.currentIndexChanged.connect(self.render)
        self.render()
    def layer(self,path,name):
        l=QgsVectorLayer(str(path),name,'ogr');assert l.isValid(),path;self.project.addMapLayer(l);return l
    def render(self):
        mode=self.mode.currentText();slot=self.slot.currentText();scope=self.scope.currentText();case=self.case.currentText();f=self.filter.currentText()
        self.issues.setSubsetString('"scope" = \'ward\' AND "priority" = \'topology_review\'' if f=='Topology review' else '"scope" = \'ward\'' if f=='All ward candidates' else '1=0')
        self.routes.setSubsetString(f'"scope" = \'{scope}\' AND "mode" = \'{mode}\' AND "slot" = \'{slot}\' AND "case" = \'{case}\'')
        self.network.setSubsetString('"_inside_ward_m" > 0' if scope=='ward' else '')
        layers=self.layers if scope=='buffer' else self.layers[:-1]
        settings=QgsMapSettings();settings.setLayers(layers);settings.setDestinationCrs(self.crs);settings.setTransformContext(self.project.transformContext())
        settings.setOutputSize(QSize(self.map.width(),self.map.height()));settings.setBackgroundColor(QColor('#f7fafb'));settings.setFlag(QgsMapSettings.Antialiasing,True)
        extent=settings.layerExtentToOutputExtent(self.buffer if scope=='buffer' else self.ward,(self.buffer if scope=='buffer' else self.ward).extent());extent.scale(1.06);settings.setExtent(extent)
        job=QgsMapRendererParallelJob(settings);job.start();job.waitForFinished();img=job.renderedImage()
        painter=QPainter(img);painter.setRenderHint(QPainter.Antialiasing);painter.setFont(QFont('DejaVu Sans',10));painter.setPen(QPen(QColor('#29485b'),2))
        mpp=settings.visibleExtent().width()/img.width();m=200;painter.drawLine(15,img.height()-22,int(15+m/mpp),img.height()-22);painter.drawText(15,img.height()-31,'200 m')
        found=next((x for x in self.routes_raw if all(x['properties'][k]==v for k,v in [('scope',scope),('mode',mode),('slot',slot),('case',case)])),None)
        if found:
            trans=QgsCoordinateTransform(QgsCoordinateReferenceSystem('EPSG:4326'),self.crs,self.project)
            for label,p,color in [('A',found['geometry']['coordinates'][0],'#087f71'),('B',found['geometry']['coordinates'][-1],'#c85f37')]:
                q=trans.transform(QgsPointXY(*p));pp=settings.mapToPixel().transform(q);x,y=round(pp.x()),round(pp.y())
                painter.setBrush(QColor(color));painter.setPen(QPen(QColor('white'),2));painter.drawEllipse(x-10,y-10,20,20);painter.drawText(x-4,y+4,label)
        painter.end();self.map.setPixmap(QPixmap.fromImage(img));self.project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(settings.visibleExtent(),self.crs))
        while self.table_slot.count():
            item=self.table_slot.takeAt(0);item.widget().deleteLater()
        rows=[]
        for cid in ['WE-01','EW-02','NS-03','SN-04','SW-SE-05']:
            x=next(x for x in self.rows if x['scope']=='ward' and x['mode']==mode and x['slot']==slot and x['case']==cid)
            y=next(x for x in self.rows if x['scope']=='buffer' and x['mode']==mode and x['slot']==slot and x['case']==cid)
            rows.append([cid,(f"{float(x['distance_m']):,.1f} m" if x['distance_m'] else x['status']),(f"{float(y['distance_m']):,.1f} m" if y['distance_m'] else y['status'])])
        self.table_slot.addWidget(table(['Case','Ward only','450 m buffer'],rows,[92,0,0]))
        selected=next(x for x in self.rows if x['scope']==scope and x['mode']==mode and x['slot']==slot and x['case']==case)
        self.status.setText(f"{case} · "+(f"{float(selected['distance_m'])/1000:.3f} km calculated" if selected['distance_m'] else selected['status']))
        graph=next(x for x in self.graphs if x['scope']==scope and x['mode']==mode and x['slot']==slot);rs=graph['restriction_status']
        self.graph_note.setText(f"{mode} · {slot} · {scope}\n{graph['nodes']:,} nodes · {graph['directed_edges']:,} directed edges · {graph['weak_components']} weak components\n{rs.get('enforced',0)+rs.get('enforced_only_no_exit',0)} enforced relations · {rs.get('excepted',0)} excepted · {rs.get('inactive',0)} inactive · {rs.get('no_eligible_transition',0)} no eligible transition\nA* expanded {selected['astar_expanded']} states; Dijkstra {selected['dijkstra_expanded']}.")
        self.map_note.setText('Research scope: original whole ways retained, even across the projected buffer edge. Only the selected named route is shown; QA candidates are not confirmed errors.')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mode',default='motorcar',choices=['motorcar','motorcycle','foot']);p.add_argument('--slot',default='midday',choices=['morning','midday']);p.add_argument('--case',default='SW-SE-05');p.add_argument('--scope',default='buffer',choices=['ward','buffer']);p.add_argument('--capture',type=Path);p.add_argument('--project',type=Path);a=p.parse_args()
    app=QgsApplication([],True);app.initQgis();w=Review(a.mode,a.slot,a.case,a.scope);w.show();app.processEvents()
    if a.project:
        w.project.setFilePathStorage(Qgis.FilePathType.Relative);w.project.setFileName(str(a.project.resolve()));assert w.project.write()
    if a.capture:
        a.capture.parent.mkdir(parents=True,exist_ok=True);assert w.grab().save(str(a.capture));print(f'Captured actual QGIS v3 review: {w.width()}×{w.height()}, QGIS {Qgis.QGIS_VERSION}');w.close();return 0
    return app.exec()
if __name__=='__main__':raise SystemExit(main())
