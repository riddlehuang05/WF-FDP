"""Shared figure typography and drawing utilities."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

INK='#172F3B'
BLUE='#155972'
MID='#32849A'
LIGHT='#96C3CE'
RUST='#B65127'
OCHRE='#D8954D'
GREY='#697E88'
GRID='#D6E0E3'
TIER=[BLUE,OCHRE,RUST]

def style():
    plt.rcParams.update({'font.size':8,'font.family':'DejaVu Sans',
        'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.55,
        'axes.edgecolor':GREY,'axes.labelcolor':INK,'axes.labelpad':3,
        'xtick.color':INK,'ytick.color':INK,'xtick.labelsize':7.25,'ytick.labelsize':7.25,
        'xtick.major.size':2.5,'ytick.major.size':2.5,'xtick.major.width':.55,'ytick.major.width':.55,
        'text.color':INK,'pdf.fonttype':42,'mathtext.fontset':'dejavusans',
        'legend.frameon':False,'legend.fontsize':7.3,'lines.linewidth':1.3,
        'pdf.compression':9,'axes.axisbelow':True})

def title(ax,s,y=1.06):
    ax.text(0,y,s,fontsize=8.7,weight='bold',ha='left',va='bottom',transform=ax.transAxes)

def save(fig,folder,name):
    fig.savefig(folder/(name+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
    fig.savefig(folder/(name+'.png'),dpi=320)
    plt.close(fig)
