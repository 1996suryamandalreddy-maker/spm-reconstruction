"""Rebuild publication Figures 4-8 and S7 from auditable sources.

Run from the repository root: python figure_scripts/manuscript/build_figures_04_to_08.py
Experimental image panels are regenerated from data/ when present; --experimental-root overrides the data location.
Without it, experimental *image components* are reused, while quantitative
panels are regenerated from distributed tables. No raw measurements are bundled.
"""
from pathlib import Path
import argparse
import json
import sys
import ast
import hashlib

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.colors import LogNorm
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'analysis'), str(ROOT / 'figure_scripts'), str(ROOT / 'figure_scripts' / 'manuscript'), str(ROOT / 'figure_scripts' / 'supplementary')]
import _compat
import figure_05_baseline_panels as B
import stm_lattice as L
import afm_calibration as C
from spm_reconstruct import get_model
from spm_data.types import ScanData

OUT = ROOT / 'figures' / 'sources'   # composed PDFs, panel components, plot data, provenance
PARTS = OUT / 'components'
DATA = OUT / 'plot_data'
for directory in (OUT, PARTS, DATA):
    directory.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':9,
 'axes.titlesize':9, 'axes.labelsize':9, 'legend.fontsize':8,
 'axes.spines.top':False, 'axes.spines.right':False,
 'pdf.fonttype':42, 'svg.fonttype':'none', 'savefig.dpi':300})
SCENES = []

# Figures are drawn at the width they will occupy in the journal, so that no
# panel is rescaled when it is placed and the 8-point minimum type size of the
# AIP graphics requirements is met in the printed figure. The layouts below were
# written for a 9 in canvas; SCALE maps them onto the 6.69 in two-column width.
COLUMN_WIDTH_IN = 6.69
SCALE = COLUMN_WIDTH_IN / 9.0
COMPOSE_DPI = 600


def sz(width, height):
    """A layout size in the original 9 in units, mapped to the final width."""
    return (width * SCALE, height * SCALE)

def save_panel(fig, name):
    # Panels are raster components (placed into the composed figures and the
    # editable deck); the composed figure PDF is the vector master.
    fig.savefig(PARTS / (name+'.png'), dpi=300, facecolor='white')
    plt.close(fig)
    return name

def panel(name, draw, size=(4.5,3.5)):
    fig, ax = plt.subplots(figsize=sz(*size), layout='constrained')
    draw(ax)
    return save_panel(fig, name)

def compose(name, size, elements, labels):
    fig = plt.figure(figsize=sz(*size))
    for component, rect in elements:
        ax = fig.add_axes(rect)
        ax.imshow(plt.imread(PARTS / (component+'.png')))
        ax.axis('off')
    for value,x,y in labels:
        fig.text(x,y,value,fontsize=12,weight='bold',va='top')
    fig.savefig(OUT / (name+'.pdf'), dpi=COMPOSE_DPI, facecolor='white')
    plt.close(fig)
    SCENES.append({'name':name,'width':size[0]*120,'height':size[1]*120,
                   'components':[{'name':n,'rect':r} for n,r in elements],
                   'labels':labels})

def clean_text(ax):
    for item in list(ax.texts):
        item.remove()
    ax.set_title('')

def figure4():
    """Paired component effects.

    Delegates to :mod:`figure_04_paired_effects`, which draws the composed figure and the
    individual panels at the same physical size so that typography, line weights
    and marker sizes match between them.  All explanatory text lives in the
    caption, not in the graphic.
    """
    import figure_04_paired_effects as P4
    P4.build(OUT, PARTS, DATA)
    rects = P4.RECTS
    SCENES.append({
        'name': 'figure_04',
        'width': P4.FIG_W * 120, 'height': P4.FIG_H * 120,
        'components': [{'name': '04_' + key, 'rect': rects[key]}
                       for key in ('A', 'B', 'C')]
                      + [{'name': '04_legend', 'rect': rects['legend']}],
        'labels': [('a', rects['A'][0] - 0.19, rects['A'][1] + rects['A'][3] + 0.03),
                   ('B', rects['B'][0] - 0.07, rects['B'][1] + rects['B'][3] + 0.03),
                   ('C', rects['C'][0] - 0.19, rects['C'][1] + rects['C'][3] + 0.03)],
    })

def figure5():
    base,kal,merged=B.load_tables()
    panels,truth=B.showcase_panels()
    # Reproducible synthetic images, not cropped from the previous figure.
    fig=plt.figure(figsize=sz(9,2.15));gs=fig.add_gridspec(1,1,left=.04,right=.99,bottom=.02,top=.88)
    B.panel_a(fig,gs[0,0],panels,truth)
    save_panel(fig,'05_A')
    for index,(title,a) in enumerate(panels):
        plt.imsave(PARTS/f'05_image_{index}.png',a,cmap='viridis',vmin=0,vmax=1)
        # Absolute-error strips, exported on the same scale panel A uses, so the
        # editable deck can place them as separate objects instead of cropping.
        if index:
            plt.imsave(PARTS/f'05_error_{index}.png',np.abs(np.asarray(a,float)-truth),cmap='magma',vmin=0,vmax=.30)
    def b(ax): B.panel_b(ax,merged);clean_text(ax)
    def c(ax): B.panel_c(ax,merged);clean_text(ax)
    def d(ax): B.panel_d(ax,base,kal);clean_text(ax)
    panel('05_B',b);panel('05_C',c);panel('05_D',d)
    cov=pd.read_csv(ROOT/'results/uncertainty_calibration/coverage_comparison_heldout.csv')
    cov=cov[(cov.region=='all')&(cov.split=='test')]
    def coverage(ax):
        ax.plot([.45,1],[.45,1],'--',color='.6',lw=1)
        for method,color,label in [('raw_gaussian','#0072B2','Raw intervals'),('validation_calibrated','#009E73','Calibrated intervals')]:
            q=cov[cov.method==method].sort_values('nominal')
            ax.plot(q.nominal,q.observed,'o-',color=color,label=label)
        ax.set(xlabel='Nominal coverage',ylabel='Empirical coverage',xlim=(.45,1),ylim=(.4,1))
        ax.legend(frameon=False,loc='upper left')
    panel('05_E',coverage)
    fig,ax=plt.subplots(figsize=sz(9,.7));ax.axis('off')
    handles=[Line2D([],[],color=B.COLOR[m],lw=2,label=B.LABEL[m]) for m in B.METHODS]
    handles += [Line2D([],[],color='.3',label='Blind'),Line2D([],[],color='.3',ls='--',label='Known mask')]
    ax.legend(handles=handles,ncol=4,frameon=False,loc='center')
    save_panel(fig,'05_legend')
    merged.to_csv(DATA/'figure05_benchmark.csv',index=False);cov.to_csv(DATA/'figure05_coverage.csv',index=False)
    compose('figure_05',(9,9),[('05_A',[.015,.75,.97,.22]),('05_B',[.01,.42,.48,.31]),('05_C',[.51,.42,.48,.31]),('05_D',[.01,.09,.48,.31]),('05_E',[.51,.09,.48,.31]),('05_legend',[.03,.002,.94,.075])],[('a',.01,.995),('b',.01,.75),('c',.51,.75),('d',.01,.42),('e',.51,.42)])

def configure_experiment(path):
    L.IMAGE_DIR=path/'data/stm_corrupt/raw';L.RESULT_DIR=path/'data/stm_corrupt/kalman_results'
    C.RAW_DIR=path/'data/afm_richard/raw'
    C.RESULT_DIR=path/'data/afm_richard/kalman_results'

def figure6(experimental):
    if experimental:
        raw,back,scan=C.load_raw('250315_Red3_MOBO')
        arrays=[]; params=[]
        for source in (raw,back):
            # Same scale normalization as notebook 10, restored for plotting.
            lo,hi=np.percentile(source,[.1,99.9]);scale=max(hi-lo,1e-12)
            norm=np.clip((source-lo)/scale,0,1).astype(np.float32)
            r=get_model('(S2, CT, G0, P1)').reconstruct(ScanData(forward=norm,Ny=norm.shape[0],Nx=norm.shape[1]))
            arrays.append((r.reconstructed*scale+lo,r.quality));params.append(r.params_used)
        fig,axes=plt.subplots(2,4,figsize=sz(9,4.6),layout='constrained')
        lo,hi=np.percentile(np.concatenate([raw.ravel(),back.ravel()])*1e9,[1,99])
        for row,(source,other) in enumerate(((raw,back),(back,raw))):
            for col,a in enumerate((source,arrays[row][0],other,arrays[row][1])):
                ax=axes[row,col]
                isq=col==3
                im=ax.imshow(a if isq else a*1e9,cmap='viridis' if isq else 'afmhot',vmin=0 if isq else lo,vmax=1 if isq else hi,interpolation='nearest')
                ax.set_xticks([]);ax.set_yticks([])
                ax.set_title(['Source','M07','Opposite pass','Quality'][col] if row==0 else '')
                fig.colorbar(im,ax=ax,fraction=.046,pad=.02,label='q' if isq else 'Height (nm)')
                plt.imsave(PARTS/f'06_image_{row}_{col}.png',a if isq else a*1e9,cmap='viridis' if isq else 'afmhot',vmin=0 if isq else lo,vmax=1 if isq else hi)
        save_panel(fig,'06_images')
        (DATA/'figure06_processing.json').write_text(json.dumps({'dataset':'250315_Red3_MOBO','registration':'native stored coordinates; no reversal or shift applied','normalization':'per-pass 0.1/99.9 percentile clipping','model':'M07','parameters':params},indent=2),encoding='utf-8')
    if not (PARTS/'06_images.png').exists():raise FileNotFoundError('Figure 6 image components missing; supply --experimental-root')
    compose('figure_06',(9,4.9),[('06_images',[.02,.01,.96,.95])],[('a',.006,.99),('b',.006,.49)])

def figure7(experimental):
    df=pd.read_csv(ROOT/'results/stm_lattice/stm_lattice_metrics.csv')
    methods=L.KALMAN_MODELS+['tv','nlm','cs','gp']
    color={m:('#0072B2' if m.startswith('M') else {'tv':'#009E73','nlm':'#E69F00','cs':'#CC79A7','gp':'#6F4C9B'}[m]) for m in methods}
    if experimental:
        from baselines import BASELINES
        from run_stm_lattice import baseline_params
        raw=L.load_raw('Si100-Ge-3'); noise=L.estimate_noise(raw)
        images=[('Raw',raw),('M07',L.load_kalman('Si100-Ge-3','M07_S2_CT_G0_P1'))]
        for key in ('cs','gp'): images.append((key.upper(),BASELINES[key](raw,None,**baseline_params(key,noise))))
        fig,axes=plt.subplots(2,4,figsize=sz(9,4.2),layout='constrained')
        lo,hi=np.percentile(raw,[1,99])
        for j,(label,a) in enumerate(images):
            axes[0,j].imshow(a,cmap='afmhot',vmin=lo,vmax=hi);axes[0,j].set_title(label)
            mag,kx,ky=L.spectrum(a,12)
            axes[1,j].imshow(mag,cmap='magma',norm=LogNorm(vmin=max(np.percentile(mag,40),1e-4),vmax=np.percentile(mag,99.99)),extent=[kx[0],kx[-1],ky[-1],ky[0]])
            axes[1,j].set_xlim(-3,3);axes[1,j].set_ylim(-3,3)
            plt.imsave(PARTS/f'07_real_{j}.png',a,cmap='afmhot',vmin=lo,vmax=hi)
            # Separate reciprocal-space image component with the displayed crop.
            f,ax=plt.subplots(figsize=sz(2,2));ax.imshow(mag,cmap='magma',norm=LogNorm(vmin=max(np.percentile(mag,40),1e-4),vmax=np.percentile(mag,99.99)),extent=[kx[0],kx[-1],ky[-1],ky[0]])
            ax.set_xlim(-3,3);ax.set_ylim(-3,3);ax.axis('off');f.subplots_adjust(0,0,1,1)
            save_panel(f,f'07_fft_{j}')
        for ax in axes.flat:ax.set_xticks([]);ax.set_yticks([])
        axes[0,0].set_ylabel('Real space');axes[1,0].set_ylabel('Reciprocal space')
        save_panel(fig,'07_A')
    if not (PARTS/'07_A.png').exists():raise FileNotFoundError('Figure 7 images missing; supply --experimental-root')
    def b(ax):
        for m in methods:
            q=df[df.method==m]
            ax.scatter(q.peak_retention,q.row_jump_suppression,s=12,color=color[m],alpha=.3)
            ax.scatter(q.peak_retention.mean(),q.row_jump_suppression.mean(),s=35,color=color[m])
        ax.axvline(1,color='.7',lw=.8);ax.axhline(1,color='.7',lw=.8)
        ax.set(xlabel='Lattice-peak retention',ylabel='Line-artifact suppression (ratio)',yscale='log')
        ax.legend(handles=[Line2D([],[],color=c,marker='o',ls='',label=n) for n,c in [('Kalman','#0072B2'),('TV','#009E73'),('NLM','#E69F00'),('CS','#CC79A7'),('GP','#6F4C9B')]],frameon=False,ncol=2,fontsize=7)
    panel('07_B',b,(4.2,3.8))
    bands=['row_jump_suppression','hf_suppression','background_suppression']
    def c(ax):
        for i,(name,ms,c) in enumerate([('Kalman',L.KALMAN_MODELS,'#0072B2'),('Classical',['tv','nlm','cs','gp'],'#777777')]):
            block=df[df.method.isin(ms)];med=block[bands].median();q=block[bands].quantile([.25,.75])
            x=np.arange(3)+(i-.5)*.34
            ax.bar(x,med,width=.3,color=c,label=name)
            ax.vlines(x,q.loc[.25],q.loc[.75],color='.2')
        ax.axhline(1,color='.5',lw=.8);ax.set_xticks(range(3),['Line\nartifact','High\nfrequency','Spectral\nbackground'])
        ax.set_ylabel('Suppression (ratio)');ax.legend(frameon=False)
    panel('07_C',c,(4.2,3.8))
    ids=['Si100-Ge-1','Si111-1','Si100-Ge-2','Si100-Ge-3']
    vals=[ast.literal_eval(df[(df.method=='raw')&(df.image==i)].iloc[0].lattice_periods_nm)[0] for i in ids]
    def d(ax):
        ax.barh(range(4),vals,color=['#0072B2']*2+['#BBBBBB']*2,height=.5)
        ax.plot([.768,.665],[0,1],'|',color='black',ms=15,mew=2)
        ax.set_yticks(range(4),['STM 1','STM 2','STM 3','STM 4']);ax.invert_yaxis()
        ax.set_xlabel('Dominant period (nm)')
        ax.legend(handles=[Patch(color='#0072B2',label='Assigned'),Patch(color='#BBBBBB',label='Unassigned'),Line2D([],[],color='black',marker='|',ls='',label='Reference')],frameon=False,fontsize=7,loc='lower right')
    panel('07_D',d,(4.2,3.8))
    df.to_csv(DATA/'figure07_lattice.csv',index=False)
    compose('figure_07',(9,7.2),[('07_A',[.03,.44,.94,.53]),('07_B',[.005,.01,.33,.4]),('07_C',[.34,.01,.32,.4]),('07_D',[.68,.01,.31,.4])],[('a',.01,.995),('b',.01,.44),('c',.34,.44),('d',.68,.44)])

def figure8():
    runs=pd.read_csv(ROOT/'results/factorial_ablation/factorial_ablation_runs_full_128x128_r5.csv',keep_default_na=False)
    runs=runs[runs.estimator=='rts'].copy()
    assert len(runs)==1440 and runs.case_id.nunique()==120
    runs['regime']=np.where(runs.artifact_type=='crash','crash_'+runs.gap_width.astype(str),runs.artifact_type)
    regimes=['clean','drift','tip_change','oscillation','crash_narrow','crash_medium','crash_wide','combined']
    cats=['Clean','Drift','Tip change','Oscillation','Gap 1','Gap 4','Gap 8','Mixed']
    colors=['#0072B2','#E69F00','#009E73','#CC79A7','#D55E00','#6F4C9B']
    families=['S2-C0-G0','S2-CT-G0','S2-CT-GC','S6-C0-G0','S6-CT-G0','S6-CT-GC']
    allrows=[]
    for index,metric in enumerate(['rmse','ssim','psd_rmse']):
        tab=runs.pivot_table(index='model_id',columns='regime',values=metric,aggfunc='mean').reindex(columns=regimes)
        low,high=tab.min(),tab.max();scores=100*(tab-low)/(high-low)
        if metric!='ssim':scores=100-scores
        for m in tab.index:
            for regime in regimes: allrows.append({'metric':metric,'model':m,'regime':regime,'value':tab.loc[m,regime],'score':scores.loc[m,regime]})
        fig,ax=plt.subplots(figsize=sz(4,4),subplot_kw={'polar':True});fig.subplots_adjust(.17,.16,.83,.82)
        angle=np.arange(8)*2*np.pi/8
        ax.set_theta_offset(np.pi/2);ax.set_theta_direction(-1)
        for m,row in scores.iterrows():
            parts=m.strip('()').replace(' ','').split(',');fam='-'.join(parts[:3])
            ax.plot(np.r_[angle,angle[0]],np.r_[row.values,row.values[0]],color=colors[families.index(fam)],ls='-' if parts[3]=='P1' else '--',lw=1.2,alpha=.85)
        ax.set_xticks(angle,cats,fontsize=8);ax.set_ylim(0,100);ax.set_yticks([25,50,75,100]);ax.tick_params(axis='y',labelsize=6)
        save_panel(fig,f'08_{index}')
    fig,ax=plt.subplots(figsize=sz(9,.7));ax.axis('off')
    ax.legend(handles=[Line2D([],[],color=c,label=n,lw=2) for c,n in zip(colors,families)]+[Line2D([],[],color='black',label='P1',ls='-'),Line2D([],[],color='black',label='P2',ls='--')],ncol=4,frameon=False,loc='center')
    save_panel(fig,'08_legend')
    pd.DataFrame(allrows).to_csv(DATA/'figure08_radar_scores.csv',index=False)
    compose('figure_08',(9,4.0),[(f'08_{i}',[i/3,.16,1/3,.78]) for i in range(3)]+[('08_legend',[.03,.005,.94,.16])],[('a',.015,.99),('b',.35,.99),('c',.68,.99)])

def figureS7(experimental):
    df=pd.read_csv(ROOT/'results/afm_calibration/afm_calibration_metrology.csv')
    import figure_S7_calibration_panels as G
    if experimental:
        G.STORED=C.RESULT_DIR
        fig=plt.figure(figsize=sz(9,2.5));gs=fig.add_gridspec(1,1,left=.02,right=.99,top=.98,bottom=.12)
        G.panel_a(fig,gs[0,0])
        for ax in fig.axes:clean_text(ax)
        fig.axes[-1].legend(frameon=False)
        save_panel(fig,'S7_A')
        def dq(ax):
            for stem,label,col in [('250315_Cali1_MOBO','Cali1','#009E73'),('250313_CaliSample_MOBO3','MOBO3','#D55E00')]:
                q=np.load(C.RESULT_DIR/(stem+'_M08_S2_CT_G0_P2.npz'))['quality'].mean(axis=1)
                ax.plot(q,color=col,label=label)
            ax.set(xlabel='Scan line',ylabel='Quality q',ylim=(0,1.05));ax.legend(frameon=False)
        panel('S7_D',dq,(4.2,3.8))
    def bias(ax):
        G.panel_b(ax,df);clean_text(ax)
        # Include the full uncertainty bars instead of clipping the P2 control.
        ax.autoscale(enable=True,axis='x')
    def repeats(ax):
        for m,col,label in [('raw trace','#777777','Raw'),('M01_S2_C0_G0_P1','#0072B2','M01'),('M07_S2_CT_G0_P1','#009E73','M07'),('M09_S2_CT_GC_P1','#E69F00','M09')]:
            q=df[df.method==m].set_index('dataset').reindex(C.CALIBRATION)
            ax.plot(range(3),q.step_height_nm,'o-',color=col,label=label)
        ax.set_xticks(range(3),['MOBO1','MOBO3','Cali1']);ax.set_ylabel('Step height (nm)');ax.legend(frameon=False,fontsize=7)
    panel('S7_B',bias,(4.2,3.8));panel('S7_C',repeats,(4.2,3.8))
    if not (PARTS/'S7_A.png').exists():raise FileNotFoundError('AFM image components missing; supply --experimental-root')
    compose('figure_S7',(9,6.2),[('S7_A',[.02,.55,.96,.41]),('S7_B',[.005,.01,.33,.51]),('S7_C',[.34,.01,.32,.51]),('S7_D',[.68,.01,.31,.51])],[('a',.01,.995),('b',.01,.55),('c',.34,.55),('d',.68,.55)])

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--experimental-root',type=Path,default=ROOT,help='folder holding data/afm_richard and data/stm_corrupt (default: this repository)')
    args=parser.parse_args()
    # Experimental panels are regenerated whenever the distributed measurements are present.
    experimental=args.experimental_root if (args.experimental_root/'data/afm_richard/raw/250315_Red3_MOBO.pickle').exists() else None
    if experimental:configure_experiment(experimental)
    else:print('experimental measurements not found under',args.experimental_root,'- reusing stored image components',flush=True)
    for function in (figure4,figure5): function();print(function.__name__+' complete',flush=True)
    figure6(experimental);print('figure6 complete',flush=True)
    figure7(experimental);print('figure7 complete',flush=True)
    figure8();figureS7(experimental)
    (OUT/'assembly.json').write_text(json.dumps(SCENES,indent=2),encoding='utf-8')
    sources=list((DATA).glob('*'))
    (OUT/'source_hashes.json').write_text(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},indent=2),encoding='utf-8')
    print('Publication figures complete',flush=True)

if __name__=='__main__':main()
