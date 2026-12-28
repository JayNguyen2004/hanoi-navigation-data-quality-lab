"""Optional native QGIS review window and evidence capture.

Runs the real QGIS renderer on exported GeoJSON, not a mock dashboard.
Requires a Python environment supplied by QGIS (e.g. system Python on Linux).
Core route_lab remains independent of QGIS.
"""
from __future__ import annotations
import argparse
import json
import os
from collections import Counter
from pathlib import Path
from qgis.core import (Qgis,QgsApplication,QgsVectorLayer,QgsProject,QgsMapSettings,
    QgsMapRendererParallelJob,QgsCoordinateReferenceSystem,QgsRectangle,QgsLineSymbol,
    QgsMarkerSymbol,QgsFillSymbol,QgsSingleSymbolRenderer,QgsRuleBasedRenderer)
from qgis.PyQt.QtCore import Qt,QSize
from qgis.PyQt.QtGui import QColor,QPixmap,QPainter,QPen,QFont
from qgis.PyQt.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QGridLayout,QFrame,
    QLabel,QComboBox,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView)

NAVY="#142c41"; MUTED="#5e7283"; BLUE="#7892a4"; GREEN="#008778"; AMBER="#d29423"; RED="#c43d36"
BG="#edf2f5"; BORDER="#dbe5ea"
STYLE="""
QWidget {font-family: 'DejaVu Sans'; font-size: 13px; color: #142c41; background: #edf2f5;}
QFrame#card {background: white; border: 1px solid #dbe5ea; border-radius: 10px;}
QFrame#banner {background: #142c41; border-radius: 10px;}
QLabel {background: transparent;}
QLabel#title {font-size: 26px; font-weight: 700; color: white;}
QLabel#subtitle {font-size: 13px; color: #c5d7e1;}
QLabel#metric {font-size: 29px; font-weight: 700;}
QLabel#metricLabel {font-size: 12px; color: #5e7283;}
QLabel#section {font-size: 17px; font-weight: 700;}
QLabel#muted {color: #5e7283; font-size: 12px;}
QComboBox {background: white; border: 1px solid #cbd8e0; padding: 7px 9px; border-radius: 5px;}
QTableWidget {background: white; border: 0px; gridline-color: #e9eff2; font-size: 12px;}
QHeaderView::section {background: #eef3f6; color: #5e7283; font-weight: 600; border: 0; padding: 6px;}
QTableWidget::item {padding-left: 4px;}
"""

def load(path): return json.loads(Path(path).read_text(encoding="utf-8"))
def make_label(text,name=""):
    lab=QLabel(str(text));lab.setObjectName(name);return lab

def box(layout=None):
    f=QFrame();f.setObjectName("card");l=layout or QVBoxLayout();f.setLayout(l);l.setContentsMargins(14,12,14,12);l.setSpacing(8);return f,l

def line_symbol(color,width,style="solid"):
    return QgsLineSymbol.createSimple({"line_color":color,"line_width":str(width),"line_style":style,"capstyle":"round","joinstyle":"round"})

def point_symbol(color,size,shape="circle"):
    return QgsMarkerSymbol.createSimple({"name":shape,"color":color,"outline_color":"#ffffff","outline_width":"0.45","size":str(size)})

def rule_renderer(rules):
    root=QgsRuleBasedRenderer.Rule(None)
    for expression,label,symbol in rules:
        r=QgsRuleBasedRenderer.Rule(symbol);r.setFilterExpression(expression);r.setLabel(label);root.appendChild(r)
    return QgsRuleBasedRenderer(root)

def style_network(layer):
    # Mutually exclusive rules, with fallback for fields absent in some extracts.
    names={f.name() for f in layer.fields()}
    bridge='coalesce("bridge",\'no\')' if "bridge" in names else "'no'"
    access='coalesce("access",\'yes\')' if "access" in names else "'yes'"
    highway='coalesce("highway",\'\')' if "highway" in names else "''"
    ground=f"{bridge} <> 'yes' AND {access} <> 'private'"
    layer.setRenderer(rule_renderer([
        (f"{bridge} = 'yes'", "Grade-separated road",line_symbol("#8c70aa",.85,"dash")),
        (f"{bridge} <> 'yes' AND {access} = 'private'", "Private road",line_symbol("#899aa6",.65,"dash")),
        (f"{ground} AND {highway} IN ('primary','secondary')", "Primary / secondary",line_symbol("#4d6d82",.65)),
        (f"{ground} AND {highway} NOT IN ('primary','secondary')", "Local roads",line_symbol("#a4b6c2",.38)),
    ]))

def style_issues(layer, dense=False):
    layer.setRenderer(rule_renderer([
        ('"severity" = \'warning\'', "Candidate warning",point_symbol(AMBER,1.65 if dense else 3.5)),
        ('"severity" = \'error\'', "Audit error",point_symbol(RED,3.0 if dense else 4.6,"diamond")),
    ]))

def style_boundary(layer):
    layer.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
        {"color":"#f4f8fa","outline_color":"#9bacb8","outline_width":".45","outline_style":"dash"})))

def table(headers,rows,widths=None):
    t=QTableWidget(len(rows),len(headers));t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().hide();t.setShowGrid(False);t.setAlternatingRowColors(True)
    t.setSelectionMode(QAbstractItemView.NoSelection);t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    if widths:
        for i,w in enumerate(widths):
            if w: t.horizontalHeader().setSectionResizeMode(i,QHeaderView.Fixed);t.setColumnWidth(i,w)
    for i,row in enumerate(rows):
        for j,v in enumerate(row):
            item=QTableWidgetItem(str(v));t.setItem(i,j,item)
            if v=="PASS": item.setForeground(QColor(GREEN))
            if v=="FAIL": item.setForeground(QColor(RED))
            if j>0 and isinstance(v,(int,float)): item.setTextAlignment(Qt.AlignRight|Qt.AlignVCenter)
        t.setRowHeight(i,24)
    t.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    t.setFixedHeight(t.horizontalHeader().sizeHint().height()+sum(t.rowHeight(i) for i in range(t.rowCount()))+8);return t

class Review(QWidget):
    def __init__(self, report_dir, boundary=None):
        super().__init__();self.report_dir=Path(report_dir).resolve();self.r=load(self.report_dir/"report.json")
        self.real=bool(self.r.get("source_metadata",{}).get("boundary_relation"));self.project=QgsProject.instance();self.project.clear()
        self.network=self.layer("network.geojson","Audited road geometry")
        self.issues=self.layer("issues.geojson","Audit issue points")
        self.routes=self.layer("routes.geojson","Route regression")
        self.boundary=self.external_layer(boundary,"OSM ward study boundary" if self.real else "Fictional test extent") if boundary else None
        style_network(self.network);style_issues(self.issues,self.real)
        self.routes.setRenderer(QgsSingleSymbolRenderer(line_symbol(GREEN,1.25)))
        if self.boundary:style_boundary(self.boundary)
        self.crs=QgsCoordinateReferenceSystem("EPSG:32648")
        self.project.setCrs(self.crs)
        if self.real:
            md=self.project.metadata();md.setTitle("Hai Ba Trung ward — road QA (© OpenStreetMap contributors, ODbL)");md.setAbstract("OSM data © OpenStreetMap contributors, ODbL 1.0. https://www.openstreetmap.org/copyright. Snapshot 2026-12-28. Experimental audit; not field-verified.");self.project.setMetadata(md)
        order=[self.issues,self.routes,self.network]+([self.boundary] if self.boundary else [])
        tree=self.project.layerTreeRoot();tree.setHasCustomLayerOrder(True);tree.setCustomLayerOrder(order)
        self.setWindowTitle("Hanoi Route QA | Native QGIS review")
        self.resize(1700,1080);self.setStyleSheet(STYLE)
        root=QVBoxLayout(self);root.setContentsMargins(16,16,16,16);root.setSpacing(12)
        banner=QFrame();banner.setObjectName("banner");bl=QVBoxLayout(banner);bl.setContentsMargins(18,14,18,14)
        bl.addWidget(make_label("Hanoi Route QA  |  Native GIS review","title"))
        bl.addWidget(make_label("LIVE OUTPUT VIEWER  ·  QGIS "+Qgis.QGIS_VERSION+("  ·  Hai Ba Trung ward | Real OSM data | 28 Dec 2026" if self.real else "  ·  Fictional road network — not actual Hanoi streets"),"subtitle"))
        root.addWidget(banner)
        row=QHBoxLayout();r=self.r
        for label,val,color in [
            ("Input → valid road parts",f"{r['input_features']} → {r['valid_lines']}",NAVY),
            ("In-boundary line length" if self.real else "Valid geometry length",f"{r['source_metadata']['projected_inside_length_km']:.2f} km" if self.real else f"{r['total_length_m']/1000:.2f} km",NAVY),
            ("Audit errors",r["error_count"],RED),("Candidate warnings",r["warning_count"],"#9a6b11"),
            ("Weak components",r["graph"]["weak_components"],NAVY)]:
            f,l=box();l.addWidget(make_label(label,"metricLabel"));q=make_label(val,"metric");q.setStyleSheet("color:"+color);l.addWidget(q);row.addWidget(f,1)
        root.addLayout(row)
        body=QHBoxLayout();body.setSpacing(12)
        mf,ml=box()
        top=QHBoxLayout();top.addWidget(make_label("Network and QA evidence","section"));top.addStretch()
        self.sev=QComboBox();self.sev.addItems(["All issue points","Warnings","Errors","Hide issues"]);top.addWidget(self.sev)
        self.route=QComboBox();self.route.addItem("All reachable routes",None);self.route.addItem("Hide routes","__none__")
        for case in r["route_tests"]:
            if case["status"]=="reachable": self.route.addItem(case["id"],case["id"])
        top.addWidget(self.route);ml.addLayout(top)
        self.map=QLabel();self.map.setFixedSize(1060,665);self.map.setAlignment(Qt.AlignCenter);self.map.setStyleSheet("background:#f4f8fa;border:1px solid #dbe5ea;")
        ml.addWidget(self.map,0,Qt.AlignHCenter)
        leg=QHBoxLayout()
        for text,color in [("━━ Major roads","#4d6d82"),("━━ Local roads","#a4b6c2"),("┄┄ Private / bridge","#8c70aa"),("━━ Test route",GREEN),("● Warning",AMBER),("◆ Error",RED)]:
            item=make_label(text);item.setStyleSheet(f"color:{color}; font-weight: 600;");leg.addWidget(item)
        leg.addStretch();ml.addLayout(leg)
        self.note=make_label("","muted");self.note.setWordWrap(True);ml.addWidget(self.note)
        body.addWidget(mf,0)
        panel,pl=box();panel.setMinimumWidth(540)
        pl.addWidget(make_label("Audit issue records","section"))
        counts=Counter((x["code"],x["severity"]) for x in r["issues"])
        rows=[[code.replace("_"," "),severity.title(),n] for (code,severity),n in sorted(counts.items(),key=lambda x:(x[0][1]!="error",-x[1],x[0][0]))]
        pl.addWidget(table(["Issue category","Severity","Count"],rows,[0,88,56]))
        pl.addWidget(make_label("Exploratory directed routes" if self.real else "Directed route regression","section"))
        routes=[[x["id"],x["status"],f"{x['distance_m']:,.2f} m" if x["distance_m"] is not None else "—","PASS" if x["passed"] is True else "FAIL" if x["passed"] is False else "—"] for x in r["route_tests"]]
        if routes: pl.addWidget(table(["Case","Outcome","Distance","Test"],routes,[0,104,94,54]))
        else: pl.addWidget(make_label("No route regression cases supplied for this fixture.","muted"))
        spatial=sum(x["coordinates"] is not None for x in r["issues"])
        graph=r["graph"]
        foot=make_label(f"Graph: {graph['nodes']:,} nodes · {graph['directed_edges']:,} directed edges · largest weak component {graph['largest_component_share']*100:.2f}%\nSpatial issue records: {spatial}/{len(r['issues'])}. Non-spatial records remain in the table. QA candidates are not field-verified defects.","muted");foot.setWordWrap(True);pl.addWidget(foot);pl.addStretch()
        body.addWidget(panel,1);root.addLayout(body,1)
        root.addWidget(make_label(("© OpenStreetMap contributors | ODbL 1.0 | openstreetmap.org/copyright | OSM snapshot 2026-12-28 05:33 UTC · EPSG:32648 · Research only" if self.real else "Source: "+r["provenance"]["source"]+"   |   Projected map: EPSG:32648 · no basemap · no live-road claims"),"muted"))
        self.sev.currentIndexChanged.connect(self.render);self.route.currentIndexChanged.connect(self.render)
        self.render()
    def external_layer(self,path,name):
        l=QgsVectorLayer(str(Path(path).resolve()),name,"ogr")
        if not l.isValid():raise ValueError(f"Cannot open {path}")
        self.project.addMapLayer(l);return l
    def layer(self,filename,name):
        return self.external_layer(self.report_dir/filename,name)
    def render(self):
        level=self.sev.currentText();choice=self.route.currentData()
        sev=level.lower()
        self.issues.setSubsetString('"severity" = \'error\'' if level=="Errors" else '"severity" = \'warning\'' if level=="Warnings" else "" if level=="All issue points" else "1=0")
        filt="" if choice is None else "1=0" if choice=="__none__" else "\"id\" = '"+str(choice).replace("'","''")+"'"
        self.routes.setSubsetString(filt)
        layers=[self.issues,self.routes,self.network]+([self.boundary] if self.boundary else [])
        settings=QgsMapSettings();settings.setLayers(layers)
        settings.setDestinationCrs(self.crs);settings.setTransformContext(self.project.transformContext())
        settings.setBackgroundColor(QColor("#f8fafb"));settings.setOutputSize(QSize(self.map.width(),self.map.height()))
        settings.setFlag(QgsMapSettings.Antialiasing,True)
        extent=settings.layerExtentToOutputExtent(self.network,self.network.extent())
        if self.boundary:
            b_extent=settings.layerExtentToOutputExtent(self.boundary,self.boundary.extent())
            if self.real:extent=b_extent
            else:extent.combineExtentWith(b_extent)
        extent.scale(1.08);settings.setExtent(extent)
        job=QgsMapRendererParallelJob(settings);job.start();job.waitForFinished()
        image=job.renderedImage()
        # Map scale from the actual output extent, not an arbitrary drawn scale.
        visible=settings.visibleExtent();mpp=visible.width()/image.width()
        metres=10**math_floor_log10(max(1,mpp*130))
        if metres/mpp<75:metres*=2
        painter=QPainter(image);painter.setRenderHint(QPainter.Antialiasing);painter.setPen(QPen(QColor(NAVY),2))
        px=18;py=image.height()-24;length=metres/mpp
        painter.drawLine(int(px),int(py),int(px+length),int(py));painter.drawLine(px,py-5,px,py+5);painter.drawLine(int(px+length),py-5,int(px+length),py+5)
        painter.setFont(QFont("DejaVu Sans",10));painter.drawText(px,py-8,f"{metres:g} m")
        painter.end()
        self.map.setPixmap(QPixmap.fromImage(image))
        self.note.setText(f"Filter: {level} · route display: {self.route.currentText()}. Issue markers may overlap; valid dead ends and boundary crossings may be flagged.")
        self.project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(visible,self.crs))
    def capture(self,path):
        QgsApplication.processEvents();target=Path(path);target.parent.mkdir(parents=True,exist_ok=True)
        ok=self.grab().save(str(target))
        if not ok:raise RuntimeError("Could not save rendered review window")
        print(f"Captured real native QGIS review widget: {target.name}, {self.width()}×{self.height()}")

def math_floor_log10(n):
    import math
    return math.floor(math.log10(n))

def main():
    global QgsReferencedRectangle
    from qgis.core import QgsReferencedRectangle
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report_dir",type=Path);p.add_argument("--boundary",type=Path)
    p.add_argument("--capture",type=Path,help="Save a real widget capture instead of starting interactive event loop")
    p.add_argument("--route",help="Select an exact reachable route case ID")
    p.add_argument("--severity",choices=["all","warnings","errors","hide"],default="all")
    p.add_argument("--project",type=Path,help="Optional QGZ project with relative data source paths")
    a=p.parse_args()
    app=QgsApplication([],True);app.initQgis()
    viewer=Review(a.report_dir,a.boundary);viewer.show();QgsApplication.processEvents()
    viewer.sev.setCurrentIndex({"all":0,"warnings":1,"errors":2,"hide":3}[a.severity])
    if a.route:
        ix=viewer.route.findData(a.route)
        if ix<0:raise ValueError("Unknown or unreachable route case")
        viewer.route.setCurrentIndex(ix)
    if a.project:
        a.project.parent.mkdir(parents=True,exist_ok=True)
        viewer.project.setFilePathStorage(Qgis.FilePathType.Relative)
        viewer.project.setFileName(str(a.project.resolve()))
        if not viewer.project.write():raise RuntimeError("Could not save QGIS project")
        print("QGIS project written:",a.project.name)
    print("QGIS version:",Qgis.QGIS_VERSION)
    print(f"Loaded actual exports: network={viewer.network.featureCount()}, issues={viewer.issues.featureCount()}, route records={viewer.routes.featureCount()}")
    if a.capture:viewer.capture(a.capture);viewer.close();return 0
    return app.exec()
if __name__=="__main__":raise SystemExit(main())
