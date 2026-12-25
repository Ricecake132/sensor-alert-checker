import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import argparse
from analyze import load_records, RH
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Generate hourly humidity and reporting coverage chart.")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--start", default="2026-11-30")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--out", type=Path, default=Path("results/hourly_humidity.png"))
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days must be positive")
    start = pd.Timestamp(args.start).normalize()
    end = start + pd.Timedelta(days=args.days)
    d, _ = load_records(args.csv, start, args.days)
    d["rh"] = d[RH]
    hours=pd.date_range(start,end-pd.Timedelta(hours=1),freq='h')
    rh=d.pivot(index='hour',columns='시리얼',values='rh').reindex(hours)
    reporting=d.groupby('hour').시리얼.nunique().reindex(hours,fill_value=0)
    valid=rh.count(axis=1)
    alarms=rh.ge(90).sum(axis=1)
    low=reporting<reporting.median()/2
    median=rh.median(axis=1).mask(low)
    q25=rh.quantile(.25,axis=1).mask(low)
    q75=rh.quantile(.75,axis=1).mask(low)
    
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.labelcolor':'#23354a','xtick.color':'#546577','ytick.color':'#546577','axes.edgecolor':'#d2dbe5','axes.spines.top':False,'axes.spines.right':False})
    fig,(ax,bx)=plt.subplots(2,1,figsize=(14,8.5),sharex=True,gridspec_kw={'height_ratios':[2.3,1]},layout='constrained')
    fig.patch.set_facecolor('white')
    fig.suptitle(f'Seongdong-gu sensor humidity | {start:%b %d} – {end-pd.Timedelta(days=1):%b %d, %Y}',fontsize=20,fontweight='bold',color='#152b43',x=.02,ha='left')
    for a in [ax,bx]:
     a.set_axisbelow(True)
     a.grid(axis='y',alpha=.65,color='#dbe4ea',linewidth=.8)
     a.grid(axis='x',alpha=.6,color='#e3e9ef',linewidth=.8)
     a.set_xlim(start,end)
     for t in hours[low]: a.axvspan(t,t+pd.Timedelta(hours=1),color='#f8d9cb',alpha=.85,zorder=0)
    highlight = 'OC3DL220021' if 'OC3DL220021' in rh and rh['OC3DL220021'].count() and rh['OC3DL220021'].dropna().eq(100).all() else None
    for s in rh:
     if s != highlight:
      ax.plot(hours,rh[s],color='#94a7b4',alpha=.18,lw=.65,zorder=1)
    ax.fill_between(hours,q25,q75,color='#38a5c6',alpha=.28,label='Middle 50% of sensors (25th–75th percentile)',zorder=2)
    ax.plot(hours,median,color='#126e94',lw=2.6,label='Hourly median',zorder=4)
    if highlight:
     ax.plot(hours,rh[highlight],color='#673caa',lw=2.2,label=f'{highlight} (100% whenever recorded)',zorder=3)
    ax.axhline(90,color='#bc452e',linestyle='--',linewidth=1.5,label='Alarm threshold: 90%',zorder=3)
    ax.set_ylim(10,105)
    ax.set_yticks([20,40,60,80,90,100])
    ax.set_ylabel('Relative humidity (%)')
    ax.set_title('Humidity readings across the sensor network',loc='left',fontsize=13,fontweight='bold',color='#23354a',pad=12)
    handles,labels=ax.get_legend_handles_labels()
    handles.insert(0,Line2D([0],[0],color='#94a7b4',lw=1.5,alpha=.7))
    labels.insert(0,'Individual sensor readings')
    ax.legend(handles,labels,loc='upper center',bbox_to_anchor=(.5,-.02),ncol=3,frameon=False,fontsize=10)
    bx.bar(hours,alarms,width=.036,color='#bc452e',alpha=.8,label='Humidity alarms (RH ≥ 90%)',align='center')
    bx.plot(hours,valid,color='#126e94',lw=1.6,label='Sensors with humidity readings')
    bx.plot(hours,reporting,color='#718091',lw=1.1,ls='--',label='Sensors reporting any record')
    if low.any():
     t = hours[low][0]
     count = int(reporting.loc[t])
     bx.annotate(f'Only {count} sensor'+('s' if count!=1 else '')+' reporting',xy=(t,count),xytext=(t+pd.Timedelta(hours=7),18),arrowprops={'arrowstyle':'->','color':'#94452f','lw':1.2},fontsize=10,color='#94452f')
    bx.set_ylim(0,82)
    bx.yaxis.set_major_locator(MultipleLocator(20))
    bx.set_ylabel('Sensor count')
    bx.set_title('Hourly alarm volume and reporting coverage',loc='left',fontsize=13,fontweight='bold',color='#23354a',pad=10)
    bx.legend(loc='upper center',bbox_to_anchor=(.5,-.29),ncol=3,frameon=False,fontsize=10)
    bx.xaxis.set_major_locator(mdates.DayLocator())
    bx.xaxis.set_major_formatter(mdates.DateFormatter('%b %d'))
    bx.set_xlabel('Sensor time (hourly bins)')
    # Add a source/method note without crowding plots.
    fig.text(.015,.005,'Observed values only. Missing hours are not interpolated. Median and percentile bands are omitted when fewer than half the usual sensors report.',ha='left',fontsize=9,color='#546577')
    # Layout: reserve footer space, and prevent final tick from implying an extra day of records.
    bx.set_xlim(start,end-pd.Timedelta(minutes=1))
    fig.get_layout_engine().set(rect=(0,.035,1,.96))
    output = args.out
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output,dpi=180,facecolor='white')
    print(output, output.stat().st_size)


if __name__ == "__main__":
    main()
