from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT=Path(__file__).resolve().parents[1]
DATA_DIR=ROOT/'data'; DASH_DIR=ROOT/'dashboards'
DATA_DIR.mkdir(parents=True,exist_ok=True); DASH_DIR.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(20261204)
n=2500
ids=np.arange(100001,100001+n)
months=pd.date_range('2024-01-01','2025-12-01',freq='MS')
app_month=rng.choice(months,n,p=(lambda q:q/q.sum())(np.array([.035,.035,.038,.04,.04,.042,.043,.043,.044,.045,.046,.047,.047,.048,.049,.05,.05,.05,.05,.05,.05,.05,.05,.05])))
# Risk grades are generated from applicant characteristics; grade A is strongest.
income=np.clip(rng.lognormal(np.log(72000),.48,n),18000,280000).round(0).astype(int)
dti=np.clip(rng.beta(2.1,7,n)*.65,0.01,.55)
credit=rng.integers(540,851,n)
emp_years=rng.choice(['<1','1-2','3-5','6-10','10+'],n,p=[.13,.19,.27,.23,.18])
util=np.clip(rng.beta(2,4,n)*.98,0,1)
score=.50*(credit-540)/310+.20*(1-dti/.55)+.16*(income-18000)/262000+.14*(1-util)
grade=np.where(score>.78,'A',np.where(score>.65,'B',np.where(score>.52,'C',np.where(score>.39,'D',np.where(score>.27,'E','F')))))
# Application amount, term and purpose
purpose=rng.choice(['Debt consolidation','Credit card payoff','Home improvement','Medical','Auto','Education','Business','Other'],n,p=[.30,.18,.14,.08,.10,.07,.06,.07])
term=rng.choice([36,60],n,p=[.68,.32])
amount=np.clip(rng.lognormal(np.log(14500),.62,n),1000,50000).round(-2).astype(int)
rate_map={'A':.079,'B':.103,'C':.132,'D':.164,'E':.199,'F':.238}
interest=np.clip(np.array([rate_map[g] for g in grade])+rng.normal(0,.012,n),.055,.32)
# Approval probability rises with stronger risk grade and stable income.
base={'A':.94,'B':.88,'C':.78,'D':.64,'E':.44,'F':.25}
appr_p=np.array([base[g] for g in grade])-.10*np.clip(dti-.30,0,.25)/.25-.07*(credit<600)
approved=rng.random(n)<appr_p
funded=approved & (rng.random(n)<.95)
# Defaults are a funded-loan outcome; probability increases with grade, DTI, utilization, and rate.
default_base={'A':.035,'B':.060,'C':.095,'D':.145,'E':.205,'F':.275}
default_p=np.array([default_base[g] for g in grade])+.12*np.maximum(dti-.25,0)+.035*util+.035*(term==60)
default_p=np.clip(default_p,.015,.48)
status=np.full(n,'Rejected',dtype=object)
status[approved]='Approved - not funded'
status[funded]='Current'
# Some loans are paid off; defaults among older funded accounts more likely to be observable.
age_months=((pd.Timestamp('2025-12-01')-pd.to_datetime(app_month)).days/30.44).astype(int)
default_event=funded & (rng.random(n)<default_p) & (age_months>=4)
paid_event=funded & ~default_event & (rng.random(n)<np.clip(age_months/54,.04,.74))
status[default_event]='Default'
status[paid_event]='Fully paid'
loan_id=np.where(funded,ids,0)
# Recovery and remaining balance are illustrative synthetic fields.
recovery_rate=np.where(default_event,rng.uniform(.05,.55,n),0)
recovered=(amount*recovery_rate).round(2)
remaining=np.where(status=='Current', (amount*rng.uniform(.35,.95,n)).round(2),np.where(status=='Default',(amount-recovered).round(2),0))
df=pd.DataFrame({'application_id':ids,'application_date':pd.to_datetime(app_month)+pd.to_timedelta(rng.integers(0,28,n),unit='D'),'loan_id':loan_id,'applicant_income_usd':income,'debt_to_income_ratio':dti.round(3),'credit_score':credit,'employment_length':emp_years,'credit_utilization':util.round(3),'risk_grade':grade,'loan_purpose':purpose,'loan_term_months':term,'requested_amount_usd':amount,'interest_rate':interest.round(4),'application_status':status,'funded_amount_usd':np.where(funded,amount,0),'recovered_amount_usd':recovered,'outstanding_balance_usd':remaining.round(2)})
# Dataset and brief data dictionary
csv=DATA_DIR/'bank_loan_applications_2500.csv'
df.to_csv(csv,index=False,date_format='%Y-%m-%d')

# Dashboard styling
plt.rcParams.update({'font.family':'DejaVu Sans'})
fig=plt.figure(figsize=(16,10),facecolor='#F4F7FB')
fig.text(.045,.955,'BANK LOAN PORTFOLIO',fontsize=23,fontweight='bold',color='#12243A')
fig.text(.045,.925,'Applications, approvals, funding & repayment risk  |  Synthetic sample · Jan 2024–Dec 2025',fontsize=10.5,color='#607187')
fund_n=int(funded.sum()); approval_rate=approved.mean(); default_rate=default_event.sum()/max(fund_n,1); funded_amt=df.funded_amount_usd.sum(); avg_rate=df.loc[funded,'interest_rate'].mean()
# KPI cards
kpis=[('APPLICATIONS',f'{n:,}','All submitted applications'),('APPROVAL RATE',f'{approval_rate:.1%}','Approved / applications'),('FUNDED LOANS',f'{fund_n:,}',f'${funded_amt/1e6:.1f}M funded'),('DEFAULT RATE',f'{default_rate:.1%}','Defaults / funded loans'),('AVG. INTEREST',f'{avg_rate:.1%}','Funded portfolio')]
for i,(label,val,sub) in enumerate(kpis):
    x=.045+i*.187
    ax=fig.add_axes([x,.79,.171,.105]);ax.set_axis_off()
    ax.add_patch(FancyBboxPatch((0,0),1,1,boxstyle='round,pad=.02,rounding_size=.06',facecolor='white',edgecolor='#E2E9F2',linewidth=1))
    ax.text(.09,.72,label,fontsize=8,color='#66788D',fontweight='bold',transform=ax.transAxes)
    ax.text(.09,.39,val,fontsize=19,color='#12243A',fontweight='bold',transform=ax.transAxes)
    ax.text(.09,.13,sub,fontsize=8,color='#718197',transform=ax.transAxes)
# Panel helper

def panel(pos,title):
    ax=fig.add_axes(pos,facecolor='white')
    for s in ax.spines.values():s.set_color('#E2E9F2')
    ax.set_title(title,loc='left',fontsize=11,fontweight='bold',color='#20344D',pad=12)
    ax.grid(axis='y',color='#EDF1F6',linewidth=.8);ax.set_axisbelow(True)
    return ax
# monthly funded and defaults
ax=panel([.055,.505,.56,.20],'Monthly funded amount & observed defaults')
monthly=df[funded].assign(month=pd.to_datetime(df.loc[funded,'application_date']).dt.to_period('M').dt.to_timestamp()).groupby('month').agg(funded=('funded_amount_usd','sum'),defaults=('application_status',lambda x:(x=='Default').sum()))
ax.bar(monthly.index,monthly.funded/1000,width=20,color='#4D83D1',alpha=.87)
ax.set_ylabel('Funded amount ($000)',fontsize=8,color='#718197');ax.tick_params(axis='both',labelsize=8,colors='#718197');ax.set_xlim(pd.Timestamp('2023-12-15'),pd.Timestamp('2026-01-01'))
ax2=ax.twinx();ax2.plot(monthly.index,monthly.defaults,color='#ED795E',linewidth=2,marker='o',markersize=2.8);ax2.tick_params(axis='y',labelsize=8,colors='#ED795E');ax2.grid(False)
# grade risk
ax=panel([.645,.505,.30,.20],'Default rate by risk grade')
order=list('ABCDEF'); funded_df=df[funded]
rates=funded_df.groupby('risk_grade').application_status.apply(lambda x:(x=='Default').mean()).reindex(order)
colors=['#38A68C','#58B49C','#8EBE83','#E5B454','#E68D5C','#D96862']
bars=ax.bar(order,rates.values*100,color=colors,width=.62)
ax.tick_params(axis='both',labelsize=8,colors='#718197');ax.set_ylim(0,max(rates.values*100)*1.25)
for b,v in zip(bars,rates.values*100):ax.text(b.get_x()+b.get_width()/2,b.get_height()+.5,f'{v:.1f}%',ha='center',fontsize=8,color='#43556A')
# approval by grade
ax=panel([.055,.12,.38,.27],'Approval rate by risk grade')
appr_by=df.groupby('risk_grade').application_status.apply(lambda x:(x!='Rejected').mean()).reindex(order)
bars=ax.bar(order,appr_by.values*100,color='#4D83D1',width=.62)
ax.set_ylabel('Approved (% of applications)',fontsize=8,color='#718197');ax.tick_params(axis='both',labelsize=8,colors='#718197');ax.set_ylim(0,110)
for b,v in zip(bars,appr_by.values*100):ax.text(b.get_x()+b.get_width()/2,b.get_height()+1,f'{v:.0f}%',ha='center',fontsize=8,color='#43556A')
# purpose default
ax=panel([.51,.12,.435,.27],'Funded loans by purpose: volume & default rate')
purp=funded_df.groupby('loan_purpose').agg(loans=('loan_id','count'),default=('application_status',lambda x:(x=='Default').mean())).sort_values('loans',ascending=True)
y=np.arange(len(purp));ax.barh(y,purp.loans,color='#8BA8CC',height=.58);ax.set_yticks(y,purp.index,fontsize=8);ax.set_xlabel('Funded loans',fontsize=8,color='#718197');ax.tick_params(axis='x',labelsize=8,colors='#718197')
axr=ax.twiny();axr.plot(purp.default.values*100,y,'o',color='#DF725C',markersize=6);axr.set_xlim(0,max(30,float(purp.default.max()*100+5)));axr.set_xlabel('Default rate (%)',fontsize=8,color='#DF725C');axr.tick_params(axis='x',labelsize=8,colors='#DF725C');axr.grid(False)
fig.text(.055,.055,'Synthetic teaching dataset (2,500 applications). Defaults are observed outcomes; younger funded loans have less time to default.',fontsize=8.3,color='#6B7D91')
fig.text(.945,.055,'Use for demonstration only',fontsize=8.3,color='#6B7D91',ha='right')
fig.savefig(DASH_DIR/'portfolio_overview.png',dpi=160,bbox_inches='tight',facecolor=fig.get_facecolor())
plt.close(fig)
print(f'Created {csv} ({len(df)} records)')
print(f'Created {DASH_DIR / "portfolio_overview.png"}')
print(f'Approval={approval_rate:.1%}; funded={fund_n}; observed default={default_rate:.1%}; funded amount=${funded_amt:,.0f}')
print(df.groupby('risk_grade').application_status.apply(lambda x:(x=='Default').sum()/max((x!='Rejected').sum(),1)).to_string())



