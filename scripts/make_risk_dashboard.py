from pathlib import Path
import pandas as pd, numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
ROOT=Path(__file__).resolve().parents[1]
O=ROOT/'data'; DASH=ROOT/'dashboards'
df=pd.read_csv(O/'bank_loan_applications_2500.csv',parse_dates=['application_date'])
fund=df[df.funded_amount_usd>0].copy(); fund['default']=(fund.application_status=='Default').astype(int); fund['vintage_q']=fund.application_date.dt.to_period('Q').astype(str)
plt.rcParams.update({'font.family':'DejaVu Sans'})
fig=plt.figure(figsize=(16,10),facecolor='#F4F7FB')
fig.text(.045,.955,'CREDIT RISK & PORTFOLIO QUALITY',fontsize=23,fontweight='bold',color='#12243A')
fig.text(.045,.925,'Segment the funded book by borrower leverage, credit profile, term and origination vintage  |  Synthetic sample',fontsize=10.5,color='#607187')
# KPI cards
metrics=[('FUNDED LOANS',f'{len(fund):,}'),('DEFAULTED',f'{fund.default.sum():,}'),('AT-RISK BALANCE',f'${fund.loc[fund.default.eq(1),"outstanding_balance_usd"].sum()/1e6:.2f}M'),('HIGH-RISK SHARE',f'{(fund.risk_grade.isin(["E","F"]).mean()):.1%}'),('60-MONTH MIX',f'{(fund.loan_term_months.eq(60).mean()):.1%}')]
for i,(lab,val) in enumerate(metrics):
 x=.045+i*.187; a=fig.add_axes([x,.79,.171,.105]);a.set_axis_off();a.add_patch(FancyBboxPatch((0,0),1,1,boxstyle='round,pad=.02,rounding_size=.06',facecolor='white',edgecolor='#E2E9F2'))
 a.text(.09,.69,lab,fontsize=8,color='#66788D',fontweight='bold',transform=a.transAxes);a.text(.09,.28,val,fontsize=19,color='#12243A',fontweight='bold',transform=a.transAxes)
def axpanel(pos,title):
 a=fig.add_axes(pos,facecolor='white')
 for s in a.spines.values():s.set_color('#E2E9F2')
 a.set_title(title,loc='left',fontsize=11,fontweight='bold',color='#20344D',pad=11);a.grid(axis='y',color='#EDF1F6',linewidth=.7);a.set_axisbelow(True);return a
# DTI x grade heatmap
ax=axpanel([.055,.49,.47,.235],'Observed default rate by risk grade and borrower DTI')
fund['dti_band']=pd.cut(fund.debt_to_income_ratio,[-.01,.15,.30,.45,1],labels=['<15%','15–29%','30–44%','45%+'])
heat=fund.pivot_table(index='risk_grade',columns='dti_band',values='default',aggfunc='mean',observed=False).reindex(list('ABCDEF'))*100
counts=fund.pivot_table(index='risk_grade',columns='dti_band',values='default',aggfunc='count',observed=False).reindex(list('ABCDEF'))
im=ax.imshow(heat.values,aspect='auto',cmap='YlOrRd',vmin=0,vmax=30)
ax.set_xticks(range(4),heat.columns);ax.set_yticks(range(6),heat.index);ax.tick_params(labelsize=8,colors='#718197');ax.set_xlabel('Debt-to-income ratio',fontsize=8,color='#718197');ax.set_ylabel('Risk grade',fontsize=8,color='#718197')
for i in range(6):
 for j in range(4):
  v=heat.iloc[i,j]; c=counts.iloc[i,j]
  ax.text(j,i,'—' if pd.isna(v) else f'{v:.0f}%\n(n={int(c)})',ha='center',va='center',fontsize=7,color='#26384D')
cb=fig.colorbar(im,ax=ax,fraction=.04,pad=.025);cb.set_label('Default rate (%)',fontsize=8,color='#718197');cb.ax.tick_params(labelsize=7)
# Vintage performance
ax=axpanel([.565,.49,.38,.235],'Quarterly vintage: funded volume & observed default rate')
v=fund.groupby('vintage_q').agg(loans=('loan_id','count'),dr=('default','mean')).sort_index();xx=np.arange(len(v))
ax.bar(xx,v.loans,color='#83A3CA',width=.7);ax.set_ylabel('Funded loans',fontsize=8,color='#718197');ax.set_xticks(xx[::2],v.index[::2],rotation=0,fontsize=7);ax.tick_params(axis='y',labelsize=8,colors='#718197')
a2=ax.twinx();a2.plot(xx,v.dr*100,color='#E8795C',marker='o',linewidth=2,markersize=4);a2.set_ylabel('Observed default (%)',fontsize=8,color='#E8795C');a2.tick_params(axis='y',labelsize=8,colors='#E8795C');a2.grid(False)
# scatter risk profile score and DTI
ax=axpanel([.055,.13,.47,.27],'Borrower profile: credit score vs DTI (funded loans)')
non=fund[fund.default.eq(0)];bad=fund[fund.default.eq(1)]
ax.scatter(non.credit_score,non.debt_to_income_ratio*100,s=13,c='#4D83D1',alpha=.28,label='No observed default',edgecolors='none')
ax.scatter(bad.credit_score,bad.debt_to_income_ratio*100,s=27,c='#E56F58',alpha=.72,label='Default',edgecolors='white',linewidths=.3)
ax.set_xlabel('Credit score',fontsize=8,color='#718197');ax.set_ylabel('Debt-to-income (%)',fontsize=8,color='#718197');ax.tick_params(labelsize=8,colors='#718197');ax.legend(frameon=False,fontsize=8,loc='upper right',markerscale=1.2)
# risk term table chart
ax=axpanel([.565,.13,.38,.27],'Default rate by grade and loan term')
g=list('ABCDEF');terms=[36,60]
for j,t in enumerate(terms):
 q=fund[fund.loan_term_months.eq(t)].groupby('risk_grade').default.agg(['mean','count']).reindex(g)
 ax.bar(np.arange(6)+(j-.5)*.34,q['mean'].values*100,width=.32,label=f'{t} months',color=['#4D83D1','#E6A75A'][j])
 for k,(rate,count) in enumerate(zip(q['mean'],q['count'])):
  if pd.notna(rate):ax.text(k+(j-.5)*.34,rate*100+.35,f'{rate*100:.0f}',ha='center',fontsize=6.5,color='#506176')
ax.set_xticks(np.arange(6),g);ax.set_ylabel('Observed defaults (%)',fontsize=8,color='#718197');ax.tick_params(labelsize=8,colors='#718197');ax.legend(frameon=False,fontsize=8);ax.set_ylim(0,None)
fig.text(.055,.055,'Observed defaults reflect the sample window and time on book. Recent vintages are less mature; compare cohorts at matched age before drawing conclusions.',fontsize=8.1,color='#6B7D91')
fig.text(.945,.055,'Synthetic teaching data · Demonstration only',fontsize=8.1,color='#6B7D91',ha='right')
fig.savefig(DASH/'credit_risk_deep_dive.png',dpi=160,bbox_inches='tight',facecolor=fig.get_facecolor());plt.close(fig)
print('Created risk deep dive')
