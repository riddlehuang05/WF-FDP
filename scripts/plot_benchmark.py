"""Distribution of saved holdout errors across paired privacy draws."""
from style import *
STEM = "benchmark_rmse_seven_methods"
TEAL, ORANGE, GRAY = BLUE, RUST, GREY
TIERS = ("Overall", "Strict")
METHODS = {
    "Concentrated": ("Cross-fitted", TEAL),
    "Arm A concentrated": ("Full-network fit", TEAL),
    "One-shot DL": ("DL/DecEB", GRAY),
    "One-shot REML": ("REML", GRAY),
    "One-shot cwNPMLE": ("cNPMLE", GRAY),
    "One-shot multivariate NPMLE": ("mNPMLE", ORANGE),
    "Thresh-DecEB": ("T-DecEB", GRAY),
}
ONE_SHOT = tuple(METHODS)[2:]


def draw(data, output, rows):
    style()
    f=plt.figure(figsize=(7.1,4.52))
    rng=np.random.default_rng(42)
    for i,network in enumerate(['Electricity','Traffic']):
        for k,tier in enumerate(TIERS):
            x0=.175+.447*k
            y0=.58-.49*i
            ax=f.add_axes([x0,y0,.29,.292])
            n=data[network,tier,'Concentrated']['n_sites']
            title(ax,f"({chr(97+i*2+k)})  {network} · {tier.lower()}  (n = {n})",1.145)
            mat=np.array([[float(r['rmse']) for r in rows if
                (r['outcome'],r['tier'],r['method'])==(network,tier,method)] for method in METHODS])
            means=mat.mean(1)
            assert mat.shape==(7,30)
            assert np.allclose(means,[data[network,tier,m]['mean_rmse'] for m in METHODS])
            best=2+np.argmin(means[2:])
            ax.axvline(means[best],ls='--',color=RUST,lw=.75)
            ax.axhspan(4.5,6.5,color='#EDF5F6',lw=0)
            for j,(m,(label,_)) in enumerate(METHODS.items()):
                y=6-j
                color=BLUE if j==0 else MID if j==1 else RUST if j==best else GREY
                ax.scatter(mat[j],y+rng.uniform(-.218,.218,30),s=5,color=color,alpha=.40,edgecolors='none')
                ax.scatter(means[j],y,s=26,c=color,edgecolors='white',lw=.55,marker='D' if j!=best else 's',zorder=4)
                ax.text(1.035,y,f'{means[j]:.4f}',ha='left',va='center',transform=ax.get_yaxis_transform(),color=color,
                        fontsize=7.45,weight='bold' if j<2 or j==best else 'normal')
            ax.text(1.035,1.03,'Mean',transform=ax.transAxes,fontsize=7.4,weight='bold')
            ax.set_yticks(range(6,-1,-1),[a[0] for a in METHODS.values()] if k==0 else [])
            ax.set_ylim(-.5,6.5)
            ax.spines['left'].set_visible(False)
            ax.tick_params(axis='y',length=0)
            ax.xaxis.set_major_locator(plt.MaxNLocator(5))
            ax.grid(axis='x',color=GRID,lw=.38)
            gain=data[network,tier,'Concentrated']['cross_fitted_rmse_reduction_pct']
            ax.text(.98,6.0,f'−{gain:.2f}%',transform=ax.get_yaxis_transform(),color=BLUE,
                    size=8.2,weight='bold',ha='right',va='center')
    f.text(.53,.012,'Holdout RMSE across 30 privacy draws',ha='center',size=8.2)
    save(f, output, STEM)
