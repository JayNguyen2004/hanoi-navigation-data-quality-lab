"""Publication figures directly from saved real OSM experiment outputs."""
import json, math
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];R=ROOT/'results/v3';D=ROOT/'data';O=ROOT/'docs/media'
def load(p):return json.loads(p.read_text())
S=load(R/'summary.json');M=load(R/'multiward/summary.json')
BLUE='#64869a';TEAL='#087f71';NAVY='#142d40';MUTED='#60798a';GOLD='#d29423';BG='#f6f9fa'
plt.rcParams.update({'font.family':'DejaVu Sans','axes.labelcolor':MUTED,'xtick.color':MUTED,'ytick.color':MUTED,'text.color':NAVY,'axes.titleweight':'bold'})
def finish(fig,path):
    fig.patch.set_facecolor(BG);fig.text(.03,.027,'© OpenStreetMap contributors · ODbL 1.0 · openstreetmap.org/copyright · 28 Dec 2026 · Research only.',fontsize=9,color=MUTED);fig.savefig(path,dpi=170,facecolor=BG);plt.close(fig)
def style(ax):
    ax.set_facecolor(BG);ax.spines[['top','right','left','bottom']].set_visible(False);ax.tick_params(length=0);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
def multi():
    fig,axs=plt.subplots(1,3,figsize=(14,6.4));fig.subplots_adjust(left=.03,right=.97,top=.77,bottom=.15,wspace=.07)
    fig.text(.03,.92,'Three post-2025 administrative wards',fontsize=23,weight='bold');fig.text(.03,.865,'Road lines selected by OSM research polygons · actual data, same preprocessing rules',fontsize=12,color=MUTED)
    areas=[('Hai Ba Trung',D/'hai-ba-trung-buffer'),('Bach Mai',D/'multiward/bach-mai'),('Cau Giay',D/'multiward/cau-giay')]
    for ax,(name,folder) in zip(axs,areas):
        fs=load(folder/'ward_roads.geojson')['features'];b=load(folder/'boundary.geojson')['features'][0]['geometry'];m=load(folder/'source_metadata.json')
        polys=[b['coordinates']] if b['type']=='Polygon' else b['coordinates']
        lons=[p[0] for poly in polys for ring in poly for p in ring];lats=[p[1] for poly in polys for ring in poly for p in ring]
        c=math.cos(math.radians(sum(lats)/len(lats)));cx=(min(lons)+max(lons))/2;cy=(min(lats)+max(lats))/2
        def xy(p):return ((p[0]-cx)*111195*c,(p[1]-cy)*111195)
        for poly in polys:
            vals=np.array([xy(p) for p in poly[0]]);ax.fill(vals[:,0],vals[:,1],facecolor='#fff',edgecolor=BLUE,linewidth=1.2,zorder=0)
        roads=[([xy(p) for p in f['geometry']['coordinates']],f['properties']['highway']) for f in fs]
        for major in [False,True]:
            seg=[pts for pts,hw in roads if (hw in ('primary','secondary','tertiary'))==major]
            ax.add_collection(LineCollection(seg,colors=BLUE if major else '#b7c5cd',linewidths=.72 if major else .34,alpha=1,zorder=2 if major else 1))
        x0,y0=xy((min(lons),min(lats)));x1,y1=xy((max(lons),max(lats)));pad=120
        ax.set(xlim=(x0-pad,x1+pad),ylim=(y0-pad,y1+pad),aspect='equal',title=name);ax.axis('off')
        ax.text(.5,-.12,f"{len(fs):,} highway ways  ·  {m['ward_area_km2']:.2f} km²",transform=ax.transAxes,ha='center',fontsize=11,weight='bold')
        ax.plot([x0,x0+200],[y0-pad*.6,y0-pad*.6],color=NAVY,lw=1.6);ax.text(x0,y0-pad*.6+35,'200 m',fontsize=8)
    finish(fig,O/'v3-three-wards.png')
def performance():
    fig,axs=plt.subplots(1,2,figsize=(13.5,6.4),gridspec_kw={'width_ratios':[1,1.1]});fig.subplots_adjust(left=.075,right=.965,top=.77,bottom=.17,wspace=.29)
    fig.text(.03,.92,'Directed routing evaluation | 480 paired comparisons',fontsize=22,weight='bold')
    fig.text(.03,.865,'Hai Ba Trung · 40 fixed endpoint pairs · 3 modes · 2 time scenarios · 2 scopes',fontsize=12,color=MUTED)
    modes=['motorcar','motorcycle','foot'];labels=['Motorcar','Motorcycle','Walking'];vals=[]
    for m in modes:vals.append([next(x['reachable'] for x in S['scenarios'] if x['slot']=='midday' and x['scope']==scope and x['mode']==m) for scope in ['ward','buffer']])
    x=np.arange(3);w=.32;a,b=axs
    for j,(label,color) in enumerate([('Ward only',BLUE),('450 m buffer',TEAL)]):
        bars=a.bar(x+(j-.5)*w,[r[j] for r in vals],w,label=label,color=color);a.bar_label(bars,fmt='%d',padding=3,fontsize=10)
    a.set_xticks(x,labels);a.set_ylim(0,45);a.set_ylabel('Reachable of 40 paired endpoints');a.set_title('Midday reachability',loc='left');a.legend(frameon=False,loc='upper center',bbox_to_anchor=(.5,1.00),ncol=2);style(a)
    rows=[next(x for x in S['scenarios'] if x['scope']=='buffer' and x['slot']=='midday' and x['mode']==m) for m in modes]
    for j,(key,label,color) in enumerate([('dijkstra_expansions_reachable','Dijkstra',BLUE),('astar_expansions_reachable','A*',TEAL)]):
        bars=b.bar(x+(j-.5)*w,[r[key] for r in rows],w,label=label,color=color);b.bar_label(bars,labels=[f'{r[key]/1000:.1f}k' for r in rows],padding=3,fontsize=10)
    b.set_xticks(x,labels);b.set_ylim(0,max(r['dijkstra_expansions_reachable'] for r in rows)*1.22);b.set_ylabel('Expanded graph states (reachable only)');b.set_title('Algorithm search effort · buffer / midday',loc='left');b.legend(frameon=False,loc='upper center',bbox_to_anchor=(.5,1.00),ncol=2);style(b)
    fig.text(.03,.075,'A* and Dijkstra matched distance/status for all 480 scenario pairs. Reachability is model behavior, not travel accuracy.',fontsize=10,color=MUTED)
    finish(fig,O/'v3-routing-benchmark.png')
if __name__=='__main__':multi();performance()
