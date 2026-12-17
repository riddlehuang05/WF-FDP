"""Count probabilities and a six-mode allocation example for Figure 1."""
from math import comb
from style import INK, BLUE, MID, LIGHT, GRID, RUST, GREY, OCHRE, plt, np, title, style, save

def counts():
    def pmf(n,k):
        return comb(n,k)*((5/8)**k*(3/8)**(n-k)+(3/8)**k*(5/8)**(n-k))/2
    uniform=np.zeros((5,5))
    fill=np.zeros_like(uniform)
    for l in range(9):
        for i in range(max(0,l-4),min(l,4)+1):
            uniform[i,l-i]=pmf(8,l)*comb(4,i)*comb(4,l-i)/comb(8,l)
        a,b=min(l,4),max(0,l-4)
        fill[a,b]+=pmf(8,l)/2
        fill[b,a]+=pmf(8,l)/2
    p=uniform+(fill-uniform)*262144/1606725
    z=np.arange(5)/2-1
    assert np.allclose([p.sum(),uniform.sum(),z@p@z,z@uniform@z],[1,1,0,1/16])
    return np.array([pmf(16,k) for k in range(17)]),p,uniform

def draw(output):
    style()
    f,axs=plt.subplots(2,3,figsize=(7.1,4.55))
    f.subplots_adjust(left=.079,right=.977,top=.898,bottom=.103,wspace=.46,hspace=.73)
    (a,b,c),(d,e,g)=axs
    total,p0,p1=counts()
    title(a,'(a)  Shared count law',1.12)
    a.bar(np.arange(17),total,width=.82,color=LIGHT,edgecolor=BLUE,lw=.62)
    a.step(np.arange(-.5,17),np.r_[total,0],where='post',ls='--',lw=1.1,c=RUST)
    a.set(xlim=(-.9,16.9),ylim=(0,.157),xticks=[0,4,8,12,16],yticks=[0,.05,.1,.15],
          xlabel='Positive days out of 16',ylabel='Probability')
    a.legend(handles=[plt.Rectangle((0,0),1,1,fc=LIGHT,ec=BLUE,label=r'$P_0$'),plt.Line2D([],[],color=RUST,ls='--',label=r'$P_1$')],loc='upper center',bbox_to_anchor=(.5,1.06),ncol=2,fontsize=7,handlelength=1.6,columnspacing=1.4)
    z=np.arange(5)/2-1
    x,y=np.meshgrid(z,z)
    for i,(ax,P,lab) in enumerate([(b,p0,'(b)  Zero variation'),(c,p1,'(c)  Site variation')]):
        title(ax,lab,1.12)
        ax.text(.0,1.015,[r'$P_0$     $\tau^2=0$',r'$P_1$     $\tau^2=d^2/16$'][i],transform=ax.transAxes,fontsize=7.8)
        ax.plot([-1,1],[-1,1],c=GREY,lw=.65,ls=':',zorder=1)
        ax.grid(color=GRID,lw=.36)
        ax.scatter(x,y,s=P.T*1610,c=[BLUE if i else RUST],alpha=.83,lw=.45,edgecolors='white',zorder=3)
        ax.set(xlim=(-1.28,1.28),ylim=(-1.28,1.28),xticks=z,yticks=z,
               xticklabels=['−1','','0','','1'],yticklabels=['−1','','0','','1'],
               xlabel=r'Half mean $Y_A/d$',ylabel=r'$Y_B/d$')
    t=np.array([1,.75,.5,.3,.15,.05])
    j=np.arange(1,7)
    B=t+.1
    omega=(3+.1)**2/80
    h=1/np.sqrt(t**2+omega)
    def solve(r):
        lo,hi=h[0],h[-1]+2*r*B[0]*h[0]
        for _ in range(64):
            x=(lo+hi)/2
            if np.maximum(x/h-1,0).dot(1/B)>2*r: hi=x
            else: lo=x
        u=np.maximum(x/h-1,0)/B
        assert np.isclose(u.sum()/2,r)
        return x,u
    level,u=solve(2)
    title(d,'(d)  Water-filling')
    d.bar(j,h,color='#EDF2F3',edgecolor=GREY,lw=.6,width=.78)
    d.bar(j,np.maximum(level-h,0),bottom=h,color=[BLUE,MID,'#5597A8',LIGHT,GREY,GREY],width=.78)
    d.axhline(level,color=RUST,lw=1.15,ls='--')
    d.text(.04,.95,r'$1/\nu_s$',color=RUST,va='top',transform=d.transAxes)
    d.set(xticks=j,ylim=(0,3.32),xlabel='Mode',ylabel='Threshold')
    title(e,'(e)  Active modes')
    budgets=np.linspace(1,5,151)
    paths=np.array([solve(r)[1] for r in budgets])
    for i,color,ls in [(3,BLUE,'-'),(4,MID,'--'),(5,RUST,'-.')]:
        e.plot(budgets,paths[:,i],color=color,ls=ls,lw=1.4,label='Mode '+str(i+1))
    e.legend(loc='upper left',borderaxespad=.12,fontsize=7,handlelength=1.8)
    e.axvline(2,c=GREY,lw=.75,ls=':',ymax=.5)
    e.set(xlim=(1,5.1),ylim=(0,paths.max()*1.06),xticks=[1,2,3,4,5],xlabel='Remaining budget',ylabel='Precision')
    title(g,'(f)  Shrinkage')
    w=t*u/(1+B*u)
    g.bar(j,w,color=BLUE,width=.74)
    g.bar(j,1-w,bottom=w,color='#D7E6E9',width=.74)
    g.set(xticks=j,ylim=(0,1),yticks=[0,.5,1],xlabel='Mode',ylabel='Prediction weight')
    g.text(3.5,.79,'Center',ha='center',color=INK,size=8.2)
    g.text(1,.05,'Site',color='white',size=6.8,rotation=90,ha='center',weight='bold')
    save(f,output,'indexed_prediction')
