"""Render static GitHub evidence from generated QA files (optional matplotlib)."""
from pathlib import Path
import json
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"docs/media"
OUT.mkdir(parents=True,exist_ok=True)
def load(p): return json.loads((ROOT/p).read_text())
navy="#142c41"; blue="#52758d"; green="#087e69"; amber="#d49a2b"; red="#be413b"; muted="#607483"; pale="#e6edf0"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":pale,"axes.labelcolor":muted,"xtick.color":muted,"ytick.color":muted,"text.color":navy,"figure.facecolor":"white","axes.facecolor":"white","savefig.facecolor":"white"})
origin=(105.84,21.03)
def xy(points):
    return ([111195*math.cos(math.radians(origin[1]))*(p[0]-origin[0]) for p in points],
            [111195*(p[1]-origin[1]) for p in points])
def draw_network(ax,case):
    net=load(f"results/{case}/network.geojson")
    issue=load(f"results/{case}/issues.geojson")
    for ft in net["features"]:
        coords=ft["geometry"]["coordinates"]
        restricted=ft["properties"].get("access")=="private"
        ax.plot(*xy(coords),color=muted if restricted else blue,ls="--" if restricted else "-",lw=2,alpha=.9,zorder=1)
        ax.scatter(*xy(coords),s=10,color=blue,zorder=2)
    for severity,color,marker in [("warning",amber,"o"),("error",red,"X")]:
        points=[f["geometry"]["coordinates"] for f in issue["features"] if f["geometry"] and f["properties"]["severity"]==severity]
        if points: ax.scatter(*xy(points),color=color,marker=marker,s=55,alpha=.85,edgecolor="white",linewidth=.7,zorder=5)
    if case=="clean":
        r=load("results/clean/report.json")
        route=next(t for t in r["route_tests"] if t["id"]=="junction route")
        ax.plot(*xy(route["coordinates"]),color=green,lw=3.5,zorder=3)
        ax.scatter(*xy([route["coordinates"][0],route["coordinates"][-1]]),facecolors="none",s=92,marker="s",edgecolor=green,linewidth=2,zorder=6)
    else:
        boundary=load("examples/synthetic_boundary.geojson")
        for ring in boundary["geometry"]["coordinates"]:
            ax.plot(*xy(ring),color="#94a3ad",lw=1.5,ls=":",zorder=0)
    ax.set_aspect("equal",adjustable="box",anchor="N");ax.grid(color=pale,lw=.65)
    ax.set_xlabel("Local east offset (m)");ax.set_ylabel("Local north offset (m)")
    ax.tick_params(labelsize=9)

fig,axes=plt.subplots(1,2,figsize=(13,5.5),gridspec_kw={"width_ratios":[1,1.22]})
fig.subplots_adjust(left=.075,right=.98,bottom=.22,top=.73,wspace=.24)
fig.text(.075,.965,"Road-network QA | Spatial evidence",fontsize=22,fontweight="bold",ha="left",va="top")
fig.text(.075,.865,"Synthetic test geometries — local metre offsets, not actual Hanoi roads",fontsize=11,color=muted)
draw_network(axes[0],"clean");draw_network(axes[1],"defects")
axes[0].set_title("A  ·  Connected fixture\n5 valid parts  /  1 weak component",loc="left",fontsize=13,fontweight="bold",pad=12)
axes[1].set_title("B  ·  Deliberate defect fixture\n13 valid parts  /  8 weak components",loc="left",fontsize=13,fontweight="bold",pad=12)
legend=[Line2D([0],[0],color=blue,lw=2,label="Road geometry"),Line2D([0],[0],color=muted,lw=2,ls="--",label="Private road"),Line2D([0],[0],color=green,lw=3,label="318.77 m test route"),Line2D([0],[0],marker="o",color="white",markerfacecolor=amber,markersize=9,label="Review warning"),Line2D([0],[0],marker="X",color="white",markerfacecolor=red,markersize=9,label="Spatial error"),Line2D([0],[0],color="#94a3ad",lw=1.5,ls=":",label="Test boundary")]
fig.legend(handles=legend,loc="lower center",bbox_to_anchor=(.53,.05),ncol=3,frameon=False,fontsize=9)
fig.text(.075,.013,"Issue markers can overlap. One invalid-coordinate error has no map location. Graph connectivity is experimental.",fontsize=9,color=muted)
fig.savefig(OUT/"qa-network.png",dpi=180);plt.close(fig)

r=load("results/defects/report.json")
counts={}
for x in r["issues"]:
    k=(x["code"],x["severity"]);counts[k]=counts.get(k,0)+1
rows=sorted(counts.items(),key=lambda x:(x[1],x[0][0]))
fig,ax=plt.subplots(figsize=(10.6,6.9));fig.subplots_adjust(left=.31,right=.91,bottom=.14,top=.80)
fig.text(.07,.965,"Defect fixture | Issue breakdown",fontweight="bold",fontsize=22,va="top")
fig.text(.07,.87,"33 issue records · 31 candidate warnings · 2 errors · fictional dataset",color=muted,fontsize=11)
names=[k[0].replace("_"," ") for k,v in rows];nums=[v for k,v in rows]
ax.barh(names,nums,color=[red if k[1]=="error" else amber for k,v in rows],height=.64)
for y,v in enumerate(nums):ax.text(v+.18,y,str(v),va="center",fontweight="bold",fontsize=10)
ax.set_xlim(0,max(nums)+2);ax.xaxis.grid(color=pale);ax.set_axisbelow(True);ax.set_xlabel("Issue records")
ax.spines["left"].set_visible(False);ax.tick_params(axis="y",length=0,labelsize=10)
fig.text(.07,.035,"Counts are QA records, not verified road defects or independent observations.",fontsize=10,color=muted)
fig.savefig(OUT/"issue-breakdown.png",dpi=180);plt.close(fig)

b=load("results/benchmark/benchmark.json")
rows=b["results"];labels=[f"{r['input_features']:,}" for r in rows];m=[r["median_s"] for r in rows]
lo=[r["median_s"]-r["min_s"] for r in rows];hi=[r["max_s"]-r["median_s"] for r in rows]
fig,ax=plt.subplots(figsize=(10.6,5.5));fig.subplots_adjust(left=.11,right=.96,bottom=.19,top=.74)
fig.text(.075,.965,"Audit performance | Synthetic scale test",fontweight="bold",fontsize=22,va="top")
fig.text(.075,.86,"Median of 3 runs per size · error bars show observed minimum and maximum",fontsize=11,color=muted)
ax.bar(labels,m,color=[blue]*4+[green],width=.55,yerr=[lo,hi],capsize=4,error_kw={"ecolor":navy,"elinewidth":1.1})
for i,v in enumerate(m):
    label=f"{v:.3f} s" if v<1 else f"{v:.2f} s"
    ax.text(i,v+hi[i]+.075,label,ha="center",va="bottom",fontsize=10,fontweight="bold")
ax.set_ylim(0,max(r["max_s"] for r in rows)*1.18);ax.set_ylabel("Audit time (seconds)");ax.set_xlabel("Input road features")
ax.yaxis.grid(color=pale);ax.set_axisbelow(True);ax.spines["left"].set_visible(False)
fig.text(.075,.045,"Python "+b["environment"]["python"]+" · audit only; excludes data creation, file I/O, exports and dashboard rendering.",fontsize=10,color=muted)
fig.savefig(OUT/"performance-benchmark.png",dpi=180);plt.close(fig)
print("Wrote:",", ".join(p.name for p in sorted(OUT.glob("*.png"))))
