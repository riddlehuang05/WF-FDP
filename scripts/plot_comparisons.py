"""Paired half-sample contrasts and the common-factor experiment."""
import csv
from style import *

def draw(data,output):
    style()
    with (data/'half_comparisons.csv').open() as file:
        v={(r['network'],r['tier'],r['window'],r['fit']):np.array([float(r[c]) for c in ['change','lower','upper']])
           for r in csv.DictReader(file)}
    assert len(v)==24 and all(l<=m<=h for m,l,h in v.values())
    f=plt.figure(figsize=(7.1,4.32))
    fits=[('Cross-half',RUST,'s',.112),('Paired-half REML',BLUE,'o',-.112)]
    for k,t in enumerate(['Overall','Strict']):
        a=f.add_axes([.15+.444*k,.564,.36,.322])
        title(a,['(a)  All sites','(b)  Strict tier'][k])
        for y in [1,3]:a.axhspan(y-.46,y+.46,color='#F1F5F6',lw=0)
        a.axvline(0,color=GREY,ls='--',lw=.75)
        for i,n in enumerate(['Electricity','Traffic','NO2','PM2.5']):
            for fit,c,m,offset in fits:
                z,lo,hi=np.arcsinh(v[n,t,'Canonical',fit]/.004)
                a.errorbar(z,3-i+offset,xerr=[[z-lo],[hi-z]],fmt=m,ms=4,markeredgewidth=.7,capsize=2,color=c,lw=1)
        ticks=np.array([-.04,-.01,0,.01,.04,.2])
        a.set_xticks(np.arcsinh(ticks/.004),['−.04','−.01','0','.01','.04','.20'])
        a.set(xlim=(-3.35,5.15),ylim=(-.54,3.54),xlabel='RMSE difference')
        a.set_yticks([3,2,1,0],['Electricity','Traffic','Beijing NO₂','Beijing PM₂.₅'] if k==0 else [])
        a.spines['left'].set_visible(False)
        a.tick_params(axis='y',length=0)
        a=f.add_axes([.15+.444*k,.089,.36,.287])
        title(a,['(c)  Traffic · all sites','(d)  Traffic · strict tier'][k])
        a.axhline(0,color=GREY,ls='--',lw=.8)
        a.grid(axis='y',lw=.4,c=GRID)
        for fit,c,m,offset in fits:
            x=np.arange(3)+offset*.83
            diff,lo,hi=np.stack([v['Traffic',t,w,fit] for w in ['Canonical','Early','Late']]).T
            if m=='o': a.axvspan(-.42,.42,color='#F1F5F6',lw=0,zorder=-1)

            a.errorbar(x,diff,yerr=[diff-lo,hi-diff],lw=1.55,capsize=3,fmt=m,ms=5,mec=c,mew=.85,color=c,label=fit)
        a.set_xticks([0,1,2],['Canonical','Early','Late'])
        a.set_xlim(-.43,2.43)
        if k==0:a.set_ylabel('RMSE difference')
        a.yaxis.set_major_locator(plt.MaxNLocator(4))
    f.legend(*a.get_legend_handles_labels(),loc='upper center',ncol=2,bbox_to_anchor=(.56,1.007))
    save(f,output,'half_comparisons')

    with (data/'common_factor.csv').open() as file:
        rows=list(csv.reader(file))[1:]
    assert len(rows)==6
    f=plt.figure(figsize=(7.1,3.51))
    for k,t in enumerate(['Overall','Strict']):
        a=f.add_axes([.085+.484*k,.20,.298,.632])
        title(a,['(a)  All sites','(b)  Strict tier'][k],1.05)
        a.axhspan(0,22,color='#E6F1F3',lw=0)
        a.axhline(0,c=INK,lw=.68)
        tab=f.add_axes([.393+.484*k,.20,.106,.632])
        tab.set(xlim=(0,1),ylim=(0,1),xticks=[],yticks=[])
        tab.set_facecolor('#F0F4F5')
        for sp in tab.spines.values(): sp.set_visible(False)
        tab.text(.5,.91,'Share = 1',ha='center',size=7.1,weight='bold')
        tab.text(.5,.82,'Gain (%)',ha='center',size=7.1)
        tab.axhline(.77,color=GRID,lw=.8)
        ticks=[-60,-40,-20,0,20]
        a.set_yticks(ticks)
        a.grid(axis='y',color=GRID,lw=.5)
        for i,(co,m,ls) in enumerate([(RUST,'s',':'),(MID,'^','--'),(BLUE,'o','-')]):
            tier,n,*cells=rows[3*k+i]
            assert tier==t
            y=np.array([float(v.rstrip('*')) for v in cells])
            a.plot(range(6),y[:6],ls=ls,c=co,label=f'{n} sites',lw=1.3)
            for x,val in enumerate(y[:6]):
                a.plot(x,val,marker=m,ms=4.5,mec=co,mew=.9,mfc='white' if '*' in cells[x] else co)
            tab.text(.5,.665-i*.239,n+' sites',ha='center',size=6.9,color=INK)
            tab.text(.5,.585-i*.239,f'{y[-1]:.1f}'.replace('-','−'),size=7.65,color=co,va='center',ha='center',weight='bold')

        a.set(xlim=(-.27,5.27),ylim=(-70,22))
        a.set_xticks(range(6),['0','.25','.50','.75','.90','.95'])
        a.set_xlabel('Common-factor share')
        if not k:a.set_ylabel('Mean paired RMSE gain (%)')
    handles=[Line2D([],[],marker=m,color=c,ls=l,ms=4,label=n) for m,c,l,n in
             [('s',RUST,':','12 sites'),('^',MID,'--','60 sites'),('o',BLUE,'-','360 sites')]]
    handles.append(Line2D([],[],marker='o',mfc='white',color=INK,ls='',ms=4,label='95% interval includes zero'))
    f.legend(handles=handles,loc='upper center',ncol=4,bbox_to_anchor=(.52,1.013))
    save(f,output,'common_factor')
