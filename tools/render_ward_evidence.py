"""Generate real-run summary chart from the audit report and graph diagnostics."""
import argparse,json
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('result_dir',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    r=json.loads((a.result_dir/'report.json').read_text()); d=json.loads((a.result_dir/'graph_diagnostics.json').read_text())
    counts=sorted(r['issue_counts'].items(),key=lambda x:x[1]); labels=[x[0].replace('_',' ') for x in counts]; vals=[x[1] for x in counts]
    fig,ax=plt.subplots(1,2,figsize=(13.5,6.4),dpi=160,gridspec_kw={'width_ratios':[1.5,1]})
    fig.patch.set_facecolor('#f7f9fb');fig.subplots_adjust(left=.24,right=.96,top=.78,bottom=.16,wspace=.39)
    fig.text(.035,.93,'Hai Ba Trung ward | Real OSM road-network QA',fontsize=22,weight='bold',color='#142c41')
    fig.text(.035,.875,'1,387 selected highway ways  ·  564 review warnings  ·  0 rule-classified errors',fontsize=12,color='#53697a')
    colors=['#a6b7bf' if k in ('unmatched_endpoint','outside_boundary') else '#d29423' for k,v in counts]
    ax[0].barh(labels,vals,color=colors,height=.7);ax[0].set_title('Candidate warnings by rule',loc='left',weight='bold',color='#142c41',pad=16)
    ax[0].set_xlim(0,max(vals)*1.14)
    for y,v in enumerate(vals):ax[0].text(v+4,y,str(v),va='center',color='#142c41',fontsize=9,weight='bold')
    ax[0].set_xlabel('Issue records');ax[0].grid(axis='x',alpha=.18);ax[0].set_axisbelow(True)
    cs=d['component_sizes'];other=sum(cs[2:])
    ax[1].bar(['Largest','Second','Other 29'],[cs[0],cs[1],other],color=['#087f71','#7892a4','#b6c4cc'],width=.6)
    for i,v in enumerate([cs[0],cs[1],other]):ax[1].text(i,v+30,f'{v:,}',ha='center',weight='bold',color='#142c41')
    ax[1].set_ylim(0,cs[0]*1.17);ax[1].yaxis.set_major_locator(MaxNLocator(5,integer=True));ax[1].set_ylabel('Graph nodes');ax[1].set_title('Weak motorcar components',loc='left',weight='bold',color='#142c41',pad=16);ax[1].grid(axis='y',alpha=.18);ax[1].set_axisbelow(True)
    for a0 in ax:
        a0.set_facecolor('#f7f9fb');a0.spines[['top','right','left','bottom']].set_visible(False);a0.tick_params(length=0,labelcolor='#53697a')
    fig.text(.035,.075,'Muted bars: unmatched endpoints and polygon-edge records can be legitimate. Warnings are not verified mapping defects.',fontsize=10,color='#53697a')
    fig.text(.035,.034,'© OpenStreetMap contributors · ODbL 1.0 · openstreetmap.org/copyright · snapshot 2026-12-28 05:33 UTC · research only',fontsize=9,color='#53697a')
    a.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.output,facecolor=fig.get_facecolor());plt.close(fig)
if __name__=='__main__':main()
