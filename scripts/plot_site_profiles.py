"""Plot paired site gains and strict-tier daily profiles on the canonical holdouts."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from style import style, title, save, BLUE, MID, LIGHT, RUST, OCHRE, GREY, GRID, TIER
import numpy as np


INPUT = "site_rmse_reduction.csv"
PROFILES = "prediction_profiles.csv"
STEM = "paired_site_gains_and_daily_profiles"
SIZE_MM = (165, 157)
PNG_DPI = 300
COFACTOR = 0.08
NETWORKS = {
    "Electricity": {"counts": (124, 123, 123), "ticks": (-1, -0.3, -0.1, 0, 0.1, 0.3, 1),
                    "limits": (-1.6, 1.8), "baseline": "Decoupled-EB",
                    "curve_limits": (0.5, 1.85), "curve_ticks": (0.5, 1, 1.5)},
    "Traffic": {"counts": (288, 287, 287), "ticks": (-0.08, 0, 0.04, 0.1, 0.2),
                "limits": (-0.105, 0.32), "baseline": "One-shot cwNPMLE",
                "curve_limits": (-1.19, 0.81), "curve_ticks": (-1, -0.5, 0, 0.5)},
}
TIERS = (("Strict", 0.25), ("Medium", 1.0), ("Relaxed", 4.0))
TEAL = "#216478"
ORANGE = "#B56337"
HOLDOUT = "#111111"
INK = "#243139"
AXIS = "#7E8890"
ZERO = "#A6ADB2"


def read_gains(root):
    with (root / INPUT).open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    by_group = {(network, tier[1]): {} for network in NETWORKS for tier in TIERS}
    seen = set()
    for row in rows:
        network, site = row["network"], int(row["site"])
        key = (network, float(row["epsilon"]))
        gain = float(row["rmse_reduction"])
        if (network, site) in seen or key not in by_group or not np.isfinite(gain):
            raise ValueError(f"Duplicate or invalid site-gain row: {row}")
        seen.add((network, site))
        by_group[key][site] = gain
    data = {}
    for network, settings in NETWORKS.items():
        for tier, expected in zip(TIERS, settings["counts"], strict=True):
            group = by_group[(network, tier[1])]
            values = np.array([group[site] for site in sorted(group)])
            low, high = settings["limits"]
            if len(values) != expected or not np.all((low < values) & (values < high)):
                raise ValueError(f"Unexpected site count or clipped gain in {network} {tier[0]}.")
            data[(network, tier[1])] = values
    selected = {}
    for network in NETWORKS:
        ranked = sorted(by_group[(network, 0.25)].items(), key=lambda item: (item[1], item[0]))
        index = (len(ranked) - 1) // 2
        site, gain = ranked[index]
        selected[network] = {"site": site, "gain": gain, "strict_rank": index + 1}
    return data, selected


def read_profiles(root, selected):
    with (root / PROFILES).open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    groups = {(network, method): {} for network, settings in NETWORKS.items()
              for method in ("Two-stage", settings["baseline"])}
    for row in rows:
        network, method = row["network"], row["method"]
        hour = int(row["hour"])
        key = (network, method)
        if (key not in groups or int(row["site"]) != selected[network]["site"]
                or hour in groups[key]):
            raise ValueError(f"Unexpected or duplicate profile row: {row}")
        values = np.array([float(row[label]) for label in ("observed", "median")])
        if not np.isfinite(values).all():
            raise ValueError(f"Invalid profile ordinates: {row}")
        groups[key][hour] = values

    profiles = {}
    hours = list(range(24))
    for network, settings in NETWORKS.items():
        two, one = (groups[(network, method)] for method in ("Two-stage", settings["baseline"]))
        if set(two) != set(hours) or set(one) != set(hours):
            raise ValueError(f"Incomplete 00:00–23:00 series for {network}.")
        two, one = (np.stack([group[hour] for hour in hours]) for group in (two, one))
        if not np.array_equal(two[:, 0], one[:, 0]):
            raise ValueError(f"Saved holdout profile differs by method for {network}.")
        profiles[network] = {"holdout": two[:, 0], "two_stage": two[:, 1], "one_shot": one[:, 1]}
        low, high = settings["curve_limits"]
        if not all(np.all((low < curve) & (curve < high)) for curve in profiles[network].values()):
            raise ValueError(f"Profile values outside display range for {network}.")
    return profiles


def transform(values):
    return np.arcsinh(np.asarray(values) / COFACTOR)


def number(value):
    return f"{value:g}".replace("-", "−")


def raincloud(ax, values, y, color, rng, limits):
    display = transform(values)
    bandwidth = np.std(display, ddof=1) * len(display) ** (-0.2)
    grid = np.linspace(max(limits[0], display.min() - 3 * bandwidth),
                       min(limits[1], display.max() + 3 * bandwidth), 300)
    density = np.exp(-0.5 * ((grid[:, None] - display) / bandwidth) ** 2).mean(axis=1)
    ax.fill_between(grid, y + 0.10, y + 0.10 + 0.36 * density / density.max(),
                    color=color, alpha=0.25, linewidth=0, zorder=2)
    ax.plot(grid, y + 0.10 + 0.36 * density / density.max(),
            color=color, linewidth=0.75, alpha=0.88, zorder=3)
    ax.scatter(display, y + rng.uniform(-0.28, -0.075, size=len(display)),
               s=4.1, color=color, alpha=0.47, linewidths=0, zorder=3)
    q1, median, q3 = transform(np.quantile(values, [0.25, 0.5, 0.75]))
    ax.plot([q1, q3], [y, y], color=color, linewidth=2.0, solid_capstyle="butt", zorder=4)
    ax.plot([median, median], [y - 0.052, y + 0.052], color=INK, linewidth=1.2, zorder=5)


def draw(data, profiles, selected, output, root):
    style()
    f=plt.figure(figsize=(7.1,5.57))
    rng=np.random.default_rng(114)
    with (root / 'mode_privacy_shares.csv').open(newline='') as file:
        shares={(row['network'],float(row['epsilon']),int(row['mode'])):float(row['final_cap_share']) for row in csv.DictReader(file)}
    for k,(network,cfg) in enumerate(NETWORKS.items()):
        x=.105+.482*k
        f.text(x,.96,network+'   ·   '+str(sum(cfg['counts']))+' sites',weight='bold',fontsize=10.1)
        a=f.add_axes([x,.682,.372,.215])
        title(a,'(a)  Site gains' if k==0 else 'Site gains',1.045)
        lim=transform(cfg['limits'])
        a.set_xlim(*lim)
        a.set_ylim(-.39,2.58)
        a.axvline(0,color=GREY,ls='--',lw=.8)
        for h,(label,eps) in enumerate(TIERS):
            v=data[network,eps]
            raincloud(a,v,2-h,TIER[h],rng,lim)
        a.set_yticks([2,1,0],[t[0] for t in TIERS])
        a.set_xticks(transform(cfg['ticks']),[number(x) for x in cfg['ticks']])
        a.spines['left'].set_visible(False)
        a.tick_params(axis='y',length=0)
        a.set_xlabel('One-shot RMSE − two-stage RMSE')
        b=f.add_axes([x,.378,.372,.186])
        title(b,'(b)  Strict site '+str(selected[network]['site']) if k==0 else 'Strict site '+str(selected[network]['site']),1.045)
        vals=profiles[network]
        b.grid(axis='y',color=GRID,lw=.42)
        b.fill_between(range(24),vals['holdout'],vals['one_shot'],color=OCHRE,alpha=.16,lw=0)
        for label,key,co,ls in [('Holdout','holdout',INK,'-'),('Two-stage','two_stage',MID,'--'),('One-shot','one_shot',RUST,':')]:
            b.plot(range(24),vals[key],ls=ls,lw=1.55,c=co,label=label)
        b.set(xlim=(0,23),xticks=[0,6,12,18,23],yticks=cfg['curve_ticks'],ylim=cfg['curve_limits'],xlabel='Hour')
        if not k:b.set_ylabel('Curve value')
        if k:b.legend(loc='lower center',bbox_to_anchor=(.5,.005),ncol=3,handlelength=1.15,
                      columnspacing=.82,handletextpad=.35,borderaxespad=0,fontsize=6.6)
        c=f.add_axes([x,.092,.372,.163])
        title(c,'(c)  Final budget by mode' if k==0 else 'Final budget by mode',1.06)
        sh=np.array([[shares[network,eps,j] for j in range(1,13)] for _,eps in TIERS])
        assert np.allclose(sh.sum(1),1)
        colors=[BLUE,MID,'#77ABB9','#ACCDD3','#F1CC9E','#DE9C65','#C57547','#AC532B','#8D4730','#6F4037','#604646','#473238']
        left=np.zeros(3)
        for j in range(12):
            c.barh([2,1,0],sh[:,j],left=left,height=.65,color=colors[j],edgecolor='white',lw=.35)
            left+=sh[:,j]
        for h,l in enumerate(sh[:,0]):
            c.text(l/2,2-h,f'{l:.1%}',ha='center',va='center',fontsize=7.2,color='white',weight='bold')
        c.set_yticks([2,1,0],[t[0] for t in TIERS])
        c.set_xticks([0,.25,.5,.75,1],['0','25','50','75','100%'])
        c.set_xlim(0,1)
        c.spines['left'].set_visible(False)
        c.tick_params(axis='y',length=0)
    f.text(.19,.016,'Mode',weight='bold',fontsize=7.5)
    for j,hue in enumerate(colors):
        x=.279+.049*j
        f.add_artist(plt.Rectangle((x,.015),.016,.018,transform=f.transFigure,color=hue,lw=0))
        f.text(x+.019,.016,str(j+1),size=7.2)
    save(f,output,STEM)
