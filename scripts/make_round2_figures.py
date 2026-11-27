#!/usr/bin/env python3
"""Build GENESIS Round 3 vector figures solely from verified JSON results.

The --help path imports only the standard library and performs no file writes.
Figures are not statistical confidence intervals. Exact source fractions, source
JSON pointers, input hashes and transformations are exported beside every plot.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
import platform
from fractions import Fraction
from pathlib import Path

DEFAULT_ROOT=Path(__file__).resolve().parents[1]
BLUE='#0072B2';ORANGE='#D55E00';GREEN='#009E73';GREY='#777777';LIGHT='#E7E9EC';INK='#181818'
SOURCES={
    'all':'reports/all_audits_solver_results.json',
    'historical':'reports/historical_5_cases_recalculation.json',
    'd1':'reports/d1_benchmarks_exact_results.json',
    'benchmark':'reports/operator_c_benchmark.json',
    'corpus':'reports/corpus_summary_round3.json',
    'd1_qualification':'Data/M6_D1_benchmarks_all.json',
    'bap1_input':'audits/PMC13153255.audit.json',
    'selection_input':'audits/PMC13065755.audit.json',
}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,obj):Path(path).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def fraction(x):return Fraction(x['pp_rational']) if isinstance(x,dict) else Fraction(str(x))
def value(x):return float(fraction(x))


def number(x,decimals=2,sign=False):
    """Retain every nonzero sign; never turn a negative bound into unsigned zero."""
    q=fraction(x);f=float(q);n=decimals
    while q and round(abs(f),n)==0 and n<12:n+=1
    text=f'{f:+.{n}f}' if sign else f'{f:.{n}f}'
    return text.replace('-','−')


def clean_axes(ax):
    for s in ['top','right']:ax.spines[s].set_visible(False)
    ax.spines['bottom'].set_color('#777777');ax.spines['left'].set_color('#777777')
    ax.tick_params(length=2.5,width=.55,pad=2)
    ax.set_axisbelow(True)


def panel(ax,letter,title):
    ax.text(-.02,1.11,letter,transform=ax.transAxes,fontweight='bold',fontsize=8,va='bottom')
    ax.text(.055,1.11,title,transform=ax.transAxes,fontsize=7.3,va='bottom')


def interval(ax,lo,hi,y,color=BLUE,lw=2.4,cap=.075,marker=None,markerfacecolor=None):
    lo=float(lo);hi=float(hi)
    if lo>hi:raise ValueError('Reversed interval')
    if lo==hi:
        ax.plot([lo],[y],marker=marker or 'o',ms=4.5,color=color,
                markerfacecolor=color if markerfacecolor is None else markerfacecolor,
                markeredgecolor=color,markeredgewidth=.9,zorder=5)
    else:
        ax.plot([lo,hi],[y,y],color=color,lw=lw,solid_capstyle='butt',zorder=4)
        ax.vlines([lo,hi],y-cap,y+cap,color=color,lw=.85,zorder=4)


def row(rows,figure,panel_id,series,source,pointer,**values):
    rec={'figure':figure,'panel':panel_id,'series':series,'source_path':source,'json_pointer':pointer,**values};rows.append(rec);return rec


def save_figure(fig,num,out,rows,caption,source_names,loaded,assumptions,plt,width_mm,height_mm):
    stem=f'Fig{num}'
    for ext in ['pdf','svg','png']:
        metadata=({'Creator':'GENESIS deterministic figures','Producer':'Matplotlib','CreationDate':None,'ModDate':None} if ext=='pdf'
                  else {'Creator':'GENESIS deterministic figures','Date':None} if ext=='svg'
                  else {'Software':'GENESIS deterministic figures'})
        fig.savefig(out/f'{stem}.{ext}',format=ext,dpi=300,metadata=metadata,facecolor='white')
    # Save the literal plotting values, including exact fractions where available.
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (out/f'{stem}_values.csv').open('w',encoding='utf-8',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    contract={'figure':stem,'width_mm':width_mm,'height_mm':height_mm,'analysis_unit':'Specified separately for each series; never pooled across studies or units.',
              'data_origin':'Verified published aggregate counts and exact audit reconstructions; Fig5 is a separate synthetic computation benchmark.',
              'interval_type':'non_probabilistic_identification_bounds' if num in (3,4) else 'not_a_statistical_interval_figure',
              'confidence_level':None,'assumptions':assumptions,'source_base':'delivery_root',
              'sources':[{'path':SOURCES[k],'sha256':loaded[k]['sha256']} for k in sorted(set(source_names))],
              'plotted_values':rows,'numeric_policy':'Read source JSON; retain exact rational endpoints and signed near-zero labels; no percentage reverse-calculation; no smoothing across uncomputed Gamma values.',
              'format_scope':{'journal_context':'Nature / Nature Communications manuscript planning','submission_stage':'manuscript draft','figure_role':'main figure','guideline_url':'https://research-figure-guide.nature.com/figures/building-and-exporting-figure-panels/','checked_date':'2026-11-27','official_guide_read':True,'official_guide_retrieval':'Official research figure guide retrieved during merged-final figure preparation; editable text, vector export, and maximum-height requirements reviewed.','compliance_claim':'No blanket journal-compliance claim. The 180-mm manuscript-layout width and documented type sizes are draft choices; the guide lists 183-mm double-column width and 5–7-pt text for final Nature figures.'}}
    dump(out/f'{stem}_contract.json',contract)
    (out/f'{stem}_caption.md').write_text(caption+'\n',encoding='utf-8')
    plt.close(fig)


def make1(out,data,plt):
    from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
    s=data['corpus']['data'];c=s['corpus'];rows=[]
    fig=plt.figure(figsize=(180/25.4,150/25.4));ax=fig.add_axes([.035,.025,.93,.93]);ax.set_xlim(0,1);ax.set_ylim(0,1);ax.axis('off')
    def box(x,y,w,h,title,subtitle='',edge=INK,face='white'):
        p=FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.008,rounding_size=0.008',edgecolor=edge,facecolor=face,linewidth=.8);ax.add_patch(p)
        ax.text(x+w/2,y+h*.65,title,ha='center',va='center',fontsize=8 if '\n' not in title else 7.4,fontweight='bold')
        if subtitle:ax.text(x+w/2,y+h*.23,subtitle,ha='center',va='center',fontsize=6.6,linespacing=1.3)
    def arrow(a,b):ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=9,linewidth=.8,color=INK,connectionstyle='arc3'))
    ax.text(0,.995,'a',fontweight='bold',fontsize=8,va='top');ax.text(.04,.995,'Two evidence channels and the current audit denominator',fontsize=8,va='top')
    supp=c['candidate_channels']['supplement_xlsx_csv'];body=c['candidate_channels']['body_jats_table_wrap'];total=c['candidate_n'];done=c['formal_completed_n'];pending=c['pending_n']
    box(.01,.78,.26,.12,f'{supp} attachment candidates','XLSX / CSV numerical source',BLUE,'#F1F7FB')
    box(.01,.59,.26,.12,f'{body} body-table candidates','JATS table-wrap integer source',GREEN,'#F0F8F5')
    box(.38,.69,.22,.14,f'{total} evidence-availability\ncandidates','All assigned candidates audited')
    box(.72,.79,.26,.13,f'{done} formal audits',f"{c['external_completed_n']} external; {c['original_methodology_overlap_n']} historical overlaps",BLUE,'#F1F7FB')
    box(.72,.59,.26,.12,f'{pending} pending','Assigned registry complete',GREY,'#F4F4F4')
    arrow((.28,.84),(.37,.78));arrow((.28,.65),(.37,.74));arrow((.61,.79),(.71,.85));arrow((.61,.73),(.71,.65))
    ax.text(.50,.535,f"Completed channel counts: {c['completed_channels']['supplement_xlsx_csv']} attachment + {c['completed_channels']['body_jats_table_wrap']} body-table audits",ha='center',fontsize=7)
    ax.plot([.01,.99],[.50,.50],color='#AAAAAA',lw=.65)
    ax.text(0,.47,'b',fontweight='bold',fontsize=8,va='top');ax.text(.04,.47,'Source-linked checklist and operator-specific feasibility',fontsize=8,va='top')
    ax.text(.5,.415,f"{s['checklist']['items_per_audit']} reporting items · analysis units kept separate · missing inputs stay missing",ha='center',fontsize=7)
    concepts=[('A','Unpaired stage margins','N, M, B → feasible overlaps\nand conditional rate bounds',.01,.235,BLUE),
              ('B','Known failures with lost linkage','H + group capacities → integer\nallocations and recovery gain',.52,.235,ORANGE),
              ('C','Batches and source reconciliation','Separate source comparisons from\nwithin-stratum / composition effects',.01,.045,GREEN),
              ('D','Selection and phenotype missingness','D1: failure-label masking\nD2: phenotype-completion bounds',.52,.045,GREY)]
    for letter,title,detail,x,y,col in concepts:
        p=FancyBboxPatch((x,y),.47,.15,boxstyle='round,pad=0.008,rounding_size=0.006',edgecolor=col,facecolor='white',linewidth=.9);ax.add_patch(p)
        ax.text(x+.022,y+.111,letter,fontweight='bold',fontsize=9,va='center')
        ax.text(x+.063,y+.111,title,fontsize=7.2,fontweight='bold',va='center')
        ax.text(x+.063,y+.052,detail,fontsize=6.9,va='center',linespacing=1.45)
    ax.text(.50,.005,'Operators run only when their required integer inputs and cohort constraints are supported.',ha='center',fontsize=6.5)
    for key in ['candidate_n','formal_completed_n','pending_n','external_completed_n','original_methodology_overlap_n']:
        row(rows,1,'a',key,SOURCES['corpus'],'/corpus/'+key,count=c[key],unit='unique_paper')
    for key in ['candidate_channels','completed_channels','pending_channels']:
        for ch,n in c[key].items():row(rows,1,'a',key+' '+ch,SOURCES['corpus'],'/corpus/'+key+'/'+ch,count=n,unit='unique_paper',evidence_channel=ch)
    row(rows,1,'b','Minimum Auditable Reporting Checklist',SOURCES['corpus'],'/checklist/items_per_audit',count=s['checklist']['items_per_audit'],unit='checklist_item')
    caption=(f"**Figure 1 | Evidence channels, audit denominator and operator scope.** The assigned evidence-availability registry contains {total} distinct candidates: {supp} from numerical XLSX/CSV attachments and {body} from qualified JATS body tables. "
             f"All {done} formal audits are complete ({c['external_completed_n']} external papers and {c['original_methodology_overlap_n']} papers also used in the original methodology); pending audits={pending}. "
             f"The completed channel counts are {c['completed_channels']['supplement_xlsx_csv']} and {c['completed_channels']['body_jats_table_wrap']}, respectively. The channels retain separate evidence provenance. "
             f"The conceptual operator panel follows a {s['checklist']['items_per_audit']}-item reporting assessment and does not imply that every audited paper supports every operator. Unknown biological counts are not replaced by zero. "
             'Counts and source JSON pointers are in Fig1_values.csv; source identity and scope are in Fig1_contract.json.')
    save_figure(fig,1,out,rows,caption,['corpus'],data,['The evidence-availability registry is fully audited; registry membership still does not imply operator execution.','One formal audit per distinct PMCID.','The two assigned evidence channels are kept distinct.','The lower panel is a conceptual method map, not a causal or empirical effect diagram.'],plt,180,150)


def make2(out,data,plt):
    from matplotlib.patches import Patch
    s=data['corpus']['data'];c=s['corpus'];o=s['operators'];n=c['formal_completed_n'];rows=[]
    fig=plt.figure(figsize=(180/25.4,165/25.4));ax=fig.add_axes([.32,.62,.63,.27]);clean_axes(ax)
    fig.text(.035,.955,'a',fontweight='bold',fontsize=8);fig.text(.075,.955,f'Operator execution and source-review availability among {n} audits',fontsize=7.7)
    ops=[('A · Marginal bounds',o['numerically_executed_counts']['A'],'/operators/numerically_executed_counts/A',BLUE,'numerical_execution'),
         ('B · Failure allocations',o['numerically_executed_counts']['B'],'/operators/numerically_executed_counts/B',BLUE,'numerical_execution'),
         ('C · Source comparison',o['C_source_comparable_available_or_performed_n'],'/operators/C_source_comparable_available_or_performed_n',GREEN,'scope_qualified_available_or_performed'),
         ('C · Batch decomposition',o['C_batch_executed_n'],'/operators/C_batch_executed_n',BLUE,'numerical_execution'),
         ('D1 · Masking benchmark',o['D1_executed_benchmark_n'],'/operators/D1_executed_benchmark_n',BLUE,'numerical_execution'),
         ('D2 · Phenotype bounds',o['numerically_executed_counts']['D2'],'/operators/numerically_executed_counts/D2',BLUE,'numerical_execution')]
    for i,(label,v,ptr,col,scope) in enumerate(ops):
        y=len(ops)-1-i;ax.barh(y,n,height=.56,color=LIGHT,edgecolor='none');ax.barh(y,v,height=.56,color=col,edgecolor=INK,linewidth=.35,hatch='//' if scope!='numerical_execution' else '')
        ax.text(v+.7,y,str(v),va='center',fontsize=7,color=INK)
        row(rows,2,'a',label,SOURCES['corpus'],ptr,count=v,denominator=n,unit='formal_audit',scope=scope)
    ax.set_yticks(range(len(ops)-1,-1,-1),[x[0] for x in ops]);ax.set_xlim(0,n+4);ax.set_xticks([0,10,20,30,40,n]);ax.set_ylim(-.55,len(ops)-.45);ax.set_xlabel('Number of audits; gray background = complete audit denominator')
    if o['C_batch_confirmed_complete_table_n']+o['C_batch_conditional_quality_hold_n']!=o['C_batch_executed_n']:
        raise ValueError('Numerical C quality categories do not exhaust the executed cases')
    fig.text(.075,.560,f"Numerical C: {o['C_batch_confirmed_complete_table_n']} confirmed complete table; {o['C_batch_conditional_quality_hold_n']} conditional descriptive decomposition (training split pending adjudication).",fontsize=6.3)
    fig.text(.075,.538,f"D1: {o['D1_two_integer_pairs_available_n']} integer pairs; {o['D1_integer_pairs_withheld_for_incomplete_benchmark_n']} incomplete benchmarks withheld; {o['D1_executed_benchmark_n']} executed.",fontsize=6.6)
    fig.text(.075,.516,f"Positive-claim rule: {o['D1_protocol_positive_claim_n']} qualify; {o['D1_eligible_positive_primary_claim_n']} included, {o['D1_quality_hold_n']} conditional benchmark on a post hoc quality hold.",fontsize=6.6)
    fig.text(.075,.494,'Source comparison and numerical C execution are separate. No adjudicated-error or claim-collapse prevalence is estimated.',fontsize=6.3)
    fig.text(.035,.46,'b',fontweight='bold',fontsize=8);fig.text(.075,.46,'Minimum Auditable Reporting Checklist: descriptive coding counts',fontsize=7.7)
    ax=fig.add_axes([.32,.125,.63,.295]);clean_axes(ax)
    short=['1 Source/version','2 Unit/linkage','3 Cohort flow','4 Group/phenotype rule','5 Endpoint/window','6 Two-stage margins','7 Linked/unlinked outcomes','8 Capacities/group totals','9 Batch/clustering','10 Source reconciliation','11 Phenotype missingness','12 Reproducible audit spec.']
    styles={'reported':(BLUE,''),'partly_reported':('#A7C9DD',''),'unreported':(ORANGE,'//'),'not_applicable':('#EEEEEE','xx')}
    for item_id in range(1,13):
        left=0;y=12-item_id;total=0
        for status in styles:
            matches=[(i,r) for i,r in enumerate(s['checklist']['status_counts']) if r['item_id']==item_id and r['status']==status]
            if not matches:continue
            index,r=matches[0];v=r['n_audits'];col,hatch=styles[status]
            ax.barh(y,v,left=left,height=.62,color=col,edgecolor='white',linewidth=.45,hatch=hatch)
            if v>=2:ax.text(left+v/2,y,str(v),ha='center',va='center',fontsize=6.2,color='white' if status=='reported' else INK)
            row(rows,2,'b',r['item_name'],SOURCES['corpus'],f'/checklist/status_counts/{index}',status=status,count=v,denominator=r['denominator'],unit='formal_audit')
            left+=v;total+=v
        if total!=n:raise ValueError(f'Checklist item {item_id} denominator mismatch')
    ax.set_yticks(range(11,-1,-1),short);ax.set_xlim(0,n);ax.set_xticks([0,10,20,30,40,n]);ax.set_ylim(-.7,11.7);ax.set_xlabel('Number of formal audits')
    handles=[Patch(facecolor=col,edgecolor=INK,linewidth=.35,hatch=hatch,label=status.replace('_',' ')) for status,(col,hatch) in styles.items()]
    ax.legend(handles=handles,ncol=4,loc='lower center',bbox_to_anchor=(.35,1.04),frameon=False,fontsize=6.1,columnspacing=1.3,handlelength=1.3)
    fig.text(.5,.060,f"Paper sampling strata: human {c['completed_species']['human']}, mouse {c['completed_species']['mouse']}; Tier 1 {c['completed_tiers']['Tier 1']}, Tier 2 {c['completed_tiers']['Tier 2']}.",ha='center',fontsize=6.5)
    fig.text(.5,.033,'AI-assisted coding and deterministic source replay; independent human double coding remains outstanding.',ha='center',fontsize=6.4)
    caption=(f"**Figure 2 | Executable inputs and reporting coverage in {n} completed audits.** (a) Numerical execution counts are A={o['numerically_executed_counts']['A']}, B={o['numerically_executed_counts']['B']}, C batch decomposition={o['C_batch_executed_n']}, D1={o['D1_executed_benchmark_n']} and D2={o['numerically_executed_counts']['D2']}. "
             f"Numerical C comprises {o['C_batch_confirmed_complete_table_n']} confirmed complete-table calculation (PMC13168238) and {o['C_batch_conditional_quality_hold_n']} conditional descriptive decomposition (PMC13065755), whose training split remains on quality hold pending adjudication. Source comparison is available or performed in a scope-qualified {o['C_source_comparable_available_or_performed_n']} audits; that count is not added to the numerical C count. D1 has {o['D1_two_integer_pairs_available_n']} pairs of integer arm totals, but {o['D1_integer_pairs_withheld_for_incomplete_benchmark_n']} incomplete benchmark cases are withheld. The original positive-primary-claim rule is met by {o['D1_protocol_positive_claim_n']} benchmarks: {o['D1_eligible_positive_primary_claim_n']} are included and {o['D1_quality_hold_n']} is conditionally calculated but held out by a transparent post hoc source-quality rule pending adjudication. "
             f"(b) The {s['checklist']['items_per_audit']} reporting items are displayed by their recorded coding status. Each row has denominator {n}; status counts are descriptive audit tallies, not estimates of the prevalence of scientific error or bias. "
             'The non-probability evidence-availability corpus and incomplete independent human coding limit generalization. Exact status counts, source pointers and normalization scope are exported in Fig2_values.csv and Fig2_contract.json.')
    for key in ['C_batch_confirmed_complete_table_n','C_batch_conditional_quality_hold_n','D1_two_integer_pairs_available_n','D1_integer_pairs_withheld_for_incomplete_benchmark_n','D1_protocol_positive_claim_n','D1_quality_hold_n','D1_eligible_positive_primary_claim_n']:
        row(rows,2,'a_annotation',key,SOURCES['corpus'],'/operators/'+key,count=o[key],unit='formal_audit',scope='eligibility_and_quality_hold_not_prevalence')
    for key in ['completed_species','completed_tiers']:
        for category,count in c[key].items():
            row(rows,2,'b_annotation',category,SOURCES['corpus'],'/corpus/'+key+'/'+category,count=count,unit='formal_audit')
    save_figure(fig,2,out,rows,caption,['corpus'],data,['The denominator is the fully audited assigned registry.','C source-review and batch-decomposition submodes are not added.','Numerical C execution includes one confirmed complete table and one conditional descriptive decomposition; execution does not resolve the latter source discrepancy.','D1 execution does not imply positive-primary-claim eligibility; the original rule and later quality hold are distinct.','Checklist results are descriptive AI-assisted coding without human agreement statistics.','Evidence-availability selection and incomplete independent human coding prevent prevalence inference.'],plt,180,165)


def make3(out,data,plt):
    H=data['historical']['data'];A=data['all']['data'];rows=[]
    bap1_groups={s['group']:s for s in data['bap1_input']['data']['operator_inputs']['operator_A_unpaired_margins']['strata']}
    training_split=next(d for d in data['selection_input']['data']['operator_inputs']['operator_C_batch_and_reconciliation']['source_discrepancies'] if d['metric']=='Training clinical-pregnancy/nonpregnancy split')
    split_a=training_split['value_a'];split_b=training_split['value_b']
    fig,axs=plt.subplots(2,2,figsize=(180/25.4,165/25.4))
    fig.subplots_adjust(left=.18,right=.97,top=.91,bottom=.105,wspace=.60,hspace=.66)
    ax=axs[0,0];clean_axes(ax);panel(ax,'a','Unpaired marginal reconstruction')
    cases=[('Shibasaki\ngroup 1 − group 0',H['case_1_shibasaki_operator_A'],SOURCES['historical'],'/case_1_shibasaki_operator_A'),
           ('BZW1 study\nsiBzw1 − siCtrl',A['PMC9636173']['operators']['A'],SOURCES['all'],'/PMC9636173/operators/A'),
           ('BAP1 study\nmzKO − CTR',A['PMC13153255']['operators']['A'],SOURCES['all'],'/PMC13153255/operators/A')]
    for i,(label,res,src,ptr) in enumerate(cases):
        y=2-i;hull_ptr='/pooled/contrast_hull' if 'pooled' in res else '/contrast_hull'
        h=res['pooled']['contrast_hull'] if 'pooled' in res else res['contrast_hull']
        lo=fraction(h['lower']);hi=fraction(h['upper']);env=res.get('loeo_envelope')
        if env:
            interval(ax,value(env['lower']),value(env['upper']),y-.16,GREY,lw=1.2,cap=.045)
            row(rows,3,'a',label.replace('\n',' ')+' leave-one-experiment envelope',src,ptr+'/loeo_envelope',lower_pp_rational=env['lower']['pp_rational'],upper_pp_rational=env['upper']['pp_rational'],unit='percentage_points',interval_type='sensitivity_envelope')
        interval(ax,lo,hi,y,BLUE)
        # Left-align near-boundary labels to retain the true endpoint and avoid clipping.
        label_x=max((float(lo)+float(hi))/2,-98)
        align='left' if float(lo)<-80 else 'center'
        if align=='left':label_x=float(lo)
        ax.text(label_x,y+.16,f'[{number(lo)}, {number(hi)}]',ha=align,va='bottom',fontsize=6.3)
        row(rows,3,'a',label.replace('\n',' '),src,ptr+hull_ptr,lower_pp_rational=str(lo),upper_pp_rational=str(hi),unit='percentage_points',interval_type='identification_bound',scope='distinct-time snapshot margins, not cumulative stage attainment' if 'PMC13153255' in ptr else 'source-constrained stage margins')
    ax.axvline(0,color=INK,lw=.65,ls='--');ax.set_yticks([2,1,0],[x[0] for x in cases]);ax.set_ylim(-1.05,2.65);ax.set_xlim(-100,25);ax.set_xticks([-100,-50,0,25]);ax.set_xlabel('Stage-conditional rate difference (pp)')
    ax.plot([],[],color=BLUE,lw=2.4,label='Exact marginal bound');ax.plot([],[],color=GREY,lw=1.2,label='Omission envelope');ax.legend(loc='lower left',frameon=False,fontsize=5.9,handlelength=1.6)
    ax=axs[0,1];clean_axes(ax);panel(ax,'b','Failure allocation and recovery')
    M=H['cases_2_3_mashiko_operators_B_C'];b=M['operator_B'];profile=M['operator_B_subtotal_recovery'];h=b['contrast_hull'];lo=value(h['lower']);hi=value(h['upper'])
    qs=[x['subtotal_q'] for x in profile['points']];ax.axhspan(lo,hi,color=LIGHT,zorder=0)
    for i,point in enumerate(profile['points']):
        q=point['subtotal_q'];ph=point['hull'];pl=value(ph['lower']);pu=value(ph['upper'])
        ax.vlines(q,pl,pu,color=ORANGE,lw=2.2);ax.hlines([pl,pu],q-.1,q+.1,color=ORANGE,lw=.8)
        row(rows,3,'b','Mashiko conditional bound',SOURCES['historical'],f'/cases_2_3_mashiko_operators_B_C/operator_B_subtotal_recovery/points/{i}',recovered_group1_failures=q,lower_pp_rational=ph['lower']['pp_rational'],upper_pp_rational=ph['upper']['pp_rational'],remaining_allocations=point['n_allocations'],unit='percentage_points')
    row(rows,3,'b','Mashiko unrestricted allocation bound',SOURCES['historical'],'/cases_2_3_mashiko_operators_B_C/operator_B',lower_pp_rational=h['lower']['pp_rational'],upper_pp_rational=h['upper']['pp_rational'],feasible_allocations=b['n_feasible_allocations'],H_unlinked_known_failures=b['H_unlinked_known_failures'],unit='percentage_points')
    ax.axhline(0,color=INK,lw=.65,ls='--');ax.set_xlim(min(qs)-.5,max(qs)+.5);ax.set_xticks(qs);ax.set_ylim(min(lo,-15)-4,max(hi,45)+8)
    ax.set_ylabel('Group 1 − group 0 rate (pp)');ax.set_xlabel('Recovered group-1 failure subtotal q')
    ax.text(.02,.98,f"All {b['n_feasible_allocations']} allocations: [{number(h['lower'])}, {number(h['upper'])}]",transform=ax.transAxes,va='top',fontsize=6.4)
    ax=axs[1,0];clean_axes(ax);panel(ax,'c','Rate decomposition: separate cohorts')
    hist=M['operator_C_kitagawa_union_3_scenarios'];ext=A['PMC13168238']['operators']['C']['kitagawa'];selection=A['PMC13065755']['operators']['C']['kitagawa']
    if hist['optimization_certification']!='exact_rational_optimization':raise ValueError('Historical C is not exact-certified; regenerate with method=dp before Fig3.')
    components=[('Within-stratum W','within_stratum_W_hull'),('Composition Q','composition_Q_hull'),('Total difference Δ','total_Delta_hull')]
    for i,(label,key) in enumerate(components):
        y=2-i
        plotted_cases=[(.20,hist,BLUE,SOURCES['historical'],'/cases_2_3_mashiko_operators_B_C/operator_C_kitagawa_union_3_scenarios','Mashiko scenario union','o'),
                       (0,ext,ORANGE,SOURCES['all'],'/PMC13168238/operators/C/kitagawa','PMC13168238 fresh-transfer PPS','D'),
                       (-.20,selection,GREEN,SOURCES['all'],'/PMC13065755/operators/C/kitagawa','PMC13065755 validation minus training','s')]
        for offset,res,colour,src,ptr,scope,marker in plotted_cases:
            if res['optimization_certification']!='exact_rational_optimization':raise ValueError('Unverified C optimum')
            conditional='PMC13065755' in ptr
            hh=res[key];interval(ax,value(hh['lower']),value(hh['upper']),y+offset,colour,lw=2.2,cap=.05,marker=marker,markerfacecolor='none' if conditional else None)
            row(rows,3,'c',scope+' '+label,src,ptr+'/'+key,lower_pp_rational=hh['lower']['pp_rational'],upper_pp_rational=hh['upper']['pp_rational'],unit='percentage_points',optimization_certification=res['optimization_certification'],scope='descriptive selected-cohort comparison conditional on printed Source Data; training split pending adjudication; not a causal batch effect' if conditional else 'within-source cohort contrast',display_marker='open_square' if conditional else marker)
    ax.axvline(0,color=INK,lw=.65,ls='--');ax.set_yticks([2,1,0],[x[0] for x in components]);ax.set_ylim(-1.65,2.65);ax.set_xlim(-5,38);ax.set_xticks([0,10,20,30]);ax.set_xlabel('Rate component (pp)')
    ax.plot([],[],color=BLUE,lw=2.2,label='Mashiko: scenario union');ax.plot([],[],marker='D',ls='',color=ORANGE,ms=4,label='PMC13168238: confirmed complete table');ax.plot([],[],marker='s',ls='',color=GREEN,markerfacecolor='none',markeredgecolor=GREEN,ms=4,label='PMC13065755: validation − train\nconditional; training split pending adjudication');legend=ax.legend(loc='lower left',frameon=True,facecolor='white',framealpha=1,fontsize=5.3,handlelength=1.6,labelspacing=.3);legend.get_frame().set_linewidth(0)
    ax=axs[1,1];clean_axes(ax);panel(ax,'d','Missing phenotype: Currie cohort')
    D=H['case_5_currie_operator_D2'];rules=[('Published\nbroad rule','published_broad_variant'),('Both cells\nmeasured','measurements_required_in_both_cells'),('Any measured\nnucleus <10 μm','any_measured_nucleus_lt_10um')]
    for i,(label,key) in enumerate(rules):
        hh=D[key]['contrast_hull'];lo=fraction(hh['lower']);hi=fraction(hh['upper']);y=2-i;interval(ax,lo,hi,y,BLUE)
        ax.text((float(lo)+float(hi))/2,y+.14,f'[{number(lo)}, {number(hi)}]',ha='center',va='bottom',fontsize=6.3,bbox={'facecolor':'white','edgecolor':'none','pad':.5},zorder=6)
        row(rows,3,'d',label.replace('\n',' '),SOURCES['historical'],'/case_5_currie_operator_D2/'+key+'/contrast_hull',lower_pp_rational=str(lo),upper_pp_rational=str(hi),unit='percentage_points',S_pos=D[key]['S_pos'],F_neg=D[key]['F_neg'])
    for record in rows:
        if record['panel']=='a':record.update(analysis_unit='embryo',endpoint='96-h blastocyst status conditional on the 72-h morula-status margin' if 'PMC13153255' in record['json_pointer'] else 'blastocyst assessment conditional on the supplied earlier-stage margin')
        elif record['panel']=='b' or (record['panel']=='c' and record['series'].startswith('Mashiko')):
            record.update(analysis_unit='focal_embryo_transfer_attempt',endpoint='focal-pup recovery at embryonic day 18.5; not postnatal live birth')
        elif record['panel']=='c' and 'PMC13065755' in record['json_pointer']:record.update(analysis_unit='single_embryo_transfer',endpoint='clinical pregnancy at 30 days; outcome-balanced retrospective training versus prospective validation')
        elif record['panel']=='c':record.update(analysis_unit='fresh_embryo_transfer_pps_participant',endpoint='live birth in the complete reported fresh-transfer PPS table')
        else:record.update(analysis_unit='selected_human_transfer',endpoint='heartbeat at seven weeks')
    ax.axvline(0,color=INK,lw=.65,ls='--');ax.set_yticks([2,1,0],[x[0] for x in rules]);ax.set_ylim(-.45,2.6);ax.set_xlim(-100,80);ax.set_xticks([-100,-50,0,50]);ax.set_xlabel('Outcome rate: phenotype + minus − (pp)')
    fig.text(.5,.026,'Finite-cohort identification bounds; no confidence level. Studies, endpoints and phenotype rules are not pooled.',ha='center',fontsize=6.6)
    caption=('**Figure 3 | Identification and reporting information in separate reconstructed cohorts.** Historical worked-example reconstructions are reported separately from the formal-audit execution inventory in Figure 2; their outputs are not added to that inventory. '
             f"(a) Exact marginal bounds from the Shibasaki case, the BZW1 study (PMC9636173), and the BAP1 study (PMC13153255); omission envelopes are shown only where separately computed. The BAP1 contrast is mzKO minus CTR and joins 72-h morula-status and 96-h blastocyst-status snapshots of the same cohort without individual pairing. These are snapshot margins, not cumulative attainment counts or a new developmental-mechanism claim. In PMC13153255, Fig. 4r reports each genotype (CTR N={bap1_groups['0']['N']}, mzKO N={bap1_groups['1']['N']}) as a single pooled IVF time-course without separate replicate-experiment rows; a leave-one-experiment-out envelope is therefore undefined and only the exact pooled bound is plotted. All bounds are conditional on the supplied margins. "
             f"(b) Mashiko has {b['n_feasible_allocations']} feasible allocations of {b['H_unlinked_known_failures']} known failures; gray shows the unrestricted hull [{number(h['lower'])}, {number(h['upper'])}] pp and vertical orange segments show the conditional hull after revealing the group-1 subtotal. The guaranteed minimum width reduction is {number(profile['guaranteed_min_width_reduction_G'])} pp. "
             f"(c) Within-stratum, composition and total rate components from the Mashiko scenario union are separate from one confirmed external complete-table calculation (PMC13168238) and one conditional descriptive calculation (PMC13065755). Mashiko uses focal-transfer attempts and focal-pup recovery at E18.5; PMC13168238 uses fresh-transfer PPS participants and live birth. PMC13065755 compares clinical pregnancy at 30 days after single-embryo transfer as prospective validation minus outcome-balanced retrospective training, across metabolic-score strata. Its open-square markers denote conditional; training split pending adjudication. The decomposition is descriptive, conditional on the printed Source Data, and cannot be interpreted as a causal or biological batch effect; Methods reports {split_a['clinical_pregnancy']}/{split_a['nonpregnancy']} training outcomes whereas Source Data reports {split_b['clinical_pregnancy']}/{split_b['nonpregnancy']}, and that discrepancy remains unresolved. Components share a joint allocation and their separate extrema must not be added. "
             '(d) Currie selected-human-transfer heartbeat outcomes at seven weeks are evaluated under three explicitly different phenotype rules. Each interval is an identification bound, without a sampling confidence level. Sources and exact rational endpoints are recorded in Fig3_values.csv and Fig3_contract.json. Historical XLSX sources were parsed directly; Mashiko also retains source-annotated text/figure inputs described in the provenance record. No PDF-transcription-only D1 case is plotted here.')
    for i,s in enumerate(data['bap1_input']['data']['operator_inputs']['operator_A_unpaired_margins']['strata']):
        row(rows,3,'a_input',s['stratum_id'],SOURCES['bap1_input'],f'/operator_inputs/operator_A_unpaired_margins/strata/{i}',N=s['N'],M=s['M'],B=s['B'],unit='embryo',scope='Source-anchored inputs to the displayed BAP1 snapshot bound')
    for i,s in enumerate(data['selection_input']['data']['operator_inputs']['operator_C_batch_and_reconciliation']['batches_and_strata']):
        row(rows,3,'c_input',s['stratum_id'],SOURCES['selection_input'],f'/operator_inputs/operator_C_batch_and_reconciliation/batches_and_strata/{i}',l1=s['l1'],y1=s['y1'],l0=s['l0'],y0=s['y0'],group1=s['group_1_label'],group0=s['group_0_label'],unit='single_embryo_transfer',scope='Source-anchored inputs to the descriptive validation-minus-training decomposition')
    save_figure(fig,3,out,rows,caption,['historical','all','bap1_input','selection_input'],data,['Counts are fixed finite-cohort margins.','Unknown allocations obey the source-recorded capacity constraints.','Displayed studies and endpoint units are separate estimands.','C extrema are exact DP results; W and Q extrema need not share the same witness.','BAP1 inputs are distinct-time stage snapshots, not cumulative attainment.','PMC13065755 is a descriptive selected-cohort decomposition conditional on printed Source Data; no causal interpretation and no resolution of the source-definition discrepancy.'],plt,180,165)


def make4(out,data,plt):
    D=data['d1']['data'];qualification=data['d1_qualification']['data'];rows=[]
    ids=[q['pmcid'] for q in qualification if q['included_in_confirmed_summary']]
    if len(ids)!=2:raise ValueError('The approved two-panel display requires the two currently included benchmarks.')
    held=[(i,q) for i,q in enumerate(qualification) if q['quality_hold_pending_adjudication']]
    fig,axs=plt.subplots(2,2,figsize=(180/25.4,150/25.4),gridspec_kw={'height_ratios':[.6,1.4]})
    fig.subplots_adjust(left=.11,right=.97,top=.91,bottom=.16,wspace=.38,hspace=.70)
    captions=[]
    for col,pmc in enumerate(ids):
        doc=D[pmc];d=doc['operators']['D']['D1'];g=doc['gamma_sensitivity']['D1'];ax=axs[0,col];clean_axes(ax)
        if not doc['operators']['D']['meta_analysis_eligibility']['eligible_for_positive_claim_collapse']:raise ValueError('Ineligible D1 benchmark selected')
        panel(ax,'ab'[col],pmc+' · masking thresholds')
        values=[d['kappa_id'],d['kappa_link']];labels=['direction unidentifiable','linked-only reversal']
        for i,(v,label) in enumerate(zip(values,labels)):
            y=1-i;ax.barh(y,v,height=.42,color=BLUE if i==0 else GREY,edgecolor=INK,linewidth=.4,hatch='' if i==0 else '//')
            ax.text(v+max(values)*.035,y,f'{v:,}',va='center',fontsize=7)
            row(rows,4,'ab'[col],pmc+' '+label,SOURCES['d1'],f'/{pmc}/operators/D/D1/'+['kappa_id','kappa_link'][i],hidden_failure_labels=v,unit='masked_failure_labels')
        ax.set_yticks([1,0],[r'$\kappa_{\mathrm{id}}$',r'$\kappa_{\mathrm{link}}$']);ax.set_xlim(0,max(values)*1.25);ax.set_ylim(-.5,1.55);ax.set_xlabel('Hidden failure labels (count)')
        g1=d['group1'];g0=d['group0'];ax.text(.01,1.02,f"{g1['y_success']:,}/{g1['n_total']:,} versus {g0['y_success']:,}/{g0['n_total']:,}",transform=ax.transAxes,fontsize=6.7)
        row(rows,4,'ab'[col],pmc+' full benchmark',SOURCES['d1'],f'/{pmc}/operators/D/D1',n1=g1['n_total'],y1=g1['y_success'],n0=g0['n_total'],y0=g0['y_success'],full_contrast_pp_rational=d['full_contrast']['pp_rational'],enumerated_mask_patterns=d['enumerated_mask_patterns'],unit=d['unit'],endpoint=d['endpoint'])
        ax=axs[1,col];clean_axes(ax);panel(ax,'cd'[col],r'$\Gamma$ sensitivity at $\kappa_{\mathrm{id}}$')
        points=g['points'];ticks=[];lower=[];upper=[];valid=[]
        for i,q in enumerate(points):
            gamma=q['gamma'];ticks.append('∞' if gamma=='inf' else str(float(Fraction(gamma))).rstrip('0').rstrip('.') if '/' in gamma else gamma)
            hh=q.get('hull');isvalid=bool(q['feasible_at_gamma'] and hh)
            if isvalid:
                lo=value(hh['lower']);hi=value(hh['upper']);ax.vlines(i,lo,hi,color=BLUE,lw=2.5);ax.hlines([lo,hi],i-.12,i+.12,color=BLUE,lw=.9);lower.append(lo);upper.append(hi);valid.append(i)
                row(rows,4,'cd'[col],pmc+' Γ point',SOURCES['d1'],f'/{pmc}/gamma_sensitivity/D1/points/{i}',gamma=gamma,feasible=True,lower_pp_rational=hh['lower']['pp_rational'],upper_pp_rational=hh['upper']['pp_rational'],unit='percentage_points',model='hidden_to_linked_failure_ratio')
            else:
                row(rows,4,'cd'[col],pmc+' Γ point',SOURCES['d1'],f'/{pmc}/gamma_sensitivity/D1/points/{i}',gamma=gamma,feasible=False,lower_pp_rational='',upper_pp_rational='',unit='percentage_points',model='hidden_to_linked_failure_ratio')
                ax.axvspan(i-.3,i+.3,color=LIGHT,zorder=0)
        ymax=max(upper)*1.15;ymin=min(-.5,min(lower)*1.4)
        ax.set_ylim(ymin,ymax);ax.axhline(0,color=INK,lw=.65,ls='--');ax.set_xlim(-.55,len(points)-.45);ax.set_xticks(range(len(points)),ticks,fontsize=6.4);ax.set_xlabel('Evaluated Γ values (discrete positions)');ax.set_ylabel('Identified live-birth rate difference (pp)')
        ax.text(0,(ymax+ymin)/2,'No feasible\nallocation',rotation=90,ha='center',va='center',fontsize=6.1)
        last=points[-1];hh=last['hull'];ax.text(.02,1.025,f"Unrestricted lower endpoint: {number(hh['lower'],decimals=3)} pp",transform=ax.transAxes,fontsize=6.4)
        gamma_min=points[0]['minimum_feasible_gamma_rational'];ax.text(.02,-.22,'Γ=1 is infeasible; minimum feasible Γ = '+number(Fraction(gamma_min),decimals=4),transform=ax.transAxes,fontsize=6.2)
        captions.append(fr"{pmc}: $\kappa_{{\mathrm{{id}}}}$={d['kappa_id']:,}, $\kappa_{{\mathrm{{link}}}}$={d['kappa_link']:,}, {d['enumerated_mask_patterns']:,} generator patterns; minimum feasible $\Gamma$={gamma_min}; unrestricted lower endpoint={hh['lower']['pp_rational']} pp")
    held_notes=[]
    for i,q in held:
        if not q['protocol_claim_eligible'] or q['included_in_confirmed_summary']:raise ValueError('Inconsistent quality-hold classification')
        row(rows,4,'caption_only',q['pmcid']+' conditional positive benchmark',SOURCES['d1_qualification'],f'/{i}',
            n1=q['n1'],y1=q['y1'],n0=q['n0'],y0=q['y0'],kappa_id=q['kappa_id'],kappa_link=q['kappa_link'],
            full_contrast_rational=q['full_contrast_rational'],unit=q['unit'],endpoint=q['endpoint'],
            protocol_claim_eligible=q['protocol_claim_eligible'],quality_hold_pending_adjudication=True,included_in_confirmed_summary=False,
            scope='Caption-only conditional computation; excluded under a transparent post hoc source-quality hold')
        held_notes.append(fr"{q['pmcid']} also meets the original positive-claim rule: its literal {q['y1']}/{q['n1']} versus {q['y0']}/{q['n0']} counts give conditional $\kappa_{{\mathrm{{id}}}}$={q['kappa_id']} and $\kappa_{{\mathrm{{link}}}}$={q['kappa_link']}. It is held out of the confirmed summary by a post hoc source-quality rule because the printed denominator/rate definition remains unresolved; the calculation does not resolve that discrepancy")
    fig.text(.5,.028,'Synthetic masking of the two included positive-claim benchmarks; an additional conditional benchmark remains on quality hold.',ha='center',fontsize=6.3)
    caption=(r'**Figure 4 | Positive-claim masking thresholds and selection sensitivity.** Panels (a,b) distinguish the first loss of direction identification ($\kappa_{\mathrm{id}}$) from strict reversal in the linked-only comparison ($\kappa_{\mathrm{link}}$). '+ '; '.join(captions)+'. '
             r'Panels (c,d) show exact lower and upper bounds only at the evaluated $\Gamma$ values, anchored to linked failures $\ell_g - y_g$. The gray $\Gamma=1$ column has no feasible integer allocation and is not a zero effect. The unrestricted endpoint $\Gamma=\infty$ is an explicit release of the finite-ratio restriction, not a finite parameter value. Rate units are per participant for PMC9527461 and per fresh IVF/ICSI cycle for PMC12769442; they are not pooled. '+'. '.join(held_notes)+'. '
             'The masks are synthetic and neither observed missingness nor an empirical collapse prevalence is estimated. Exact counts, rational bounds, scope and source pointers accompany this figure in its numerical table and contract.')
    save_figure(fig,4,out,rows,caption,['d1','d1_qualification'],data,['Complete reported benchmark counts are held fixed.','The label masks are synthetic stress tests, not inferred observed failures.','Finite Gamma restricts hidden-to-linked failure ratios.','Infeasible lattice points remain absent.','Two included positive-primary-claim benchmarks are plotted; the additional original-rule-eligible benchmark is conditional and on a disclosed post hoc quality hold.'],plt,180,150)


def dot_benchmark(ax,groups,runs,key,labels,colours,format_key='method'):
    import statistics
    for i,g in enumerate(groups):
        vals=[r[key] for r in runs if r[format_key]==g];offsets=[(j-(len(vals)-1)/2)*.09 for j in range(len(vals))]
        ax.scatter([i+x for x in offsets],vals,s=15,marker='o' if i==0 else 's',facecolor='white',edgecolor=colours[i],linewidth=.8,zorder=4)
        med=statistics.median(vals);ax.hlines(med,i-.27,i+.27,color=colours[i],lw=2.1,zorder=3);ax.text(i,max(vals)*1.08,f'{med:,.2f}',ha='center',fontsize=6.5)
    ax.set_xticks(range(len(groups)),labels);ax.set_xlim(-.6,len(groups)-.4);ax.set_ylim(0,max(r[key] for r in runs)*1.35);clean_axes(ax);ax.grid(axis='y',lw=.4,color='#DDDDDD')


def make5(out,data,plt):
    b=data['benchmark']['data'];small=b['full_union_comparison'];large=b['fixed_subtotal_comparison'];rows=[]
    fig,axs=plt.subplots(2,2,figsize=(180/25.4,145/25.4));fig.subplots_adjust(left=.115,right=.97,top=.87,bottom=.18,hspace=.72,wspace=.37)
    ax=axs[0,0];panel(ax,'a',f"Full allocation union · H={small['H']}")
    dot_benchmark(ax,['dp','milp'],small['runs'],'elapsed_ms',['Exact DP','Numerical MILP'],[BLUE,ORANGE]);ax.set_ylabel('Complete union solve time (ms)')
    for i,r in enumerate(small['runs']):row(rows,5,'a',r['method'],SOURCES['benchmark'],f'/full_union_comparison/runs/{i}',repeat=r['repeat'],elapsed_ms=r['elapsed_ms'],unit='milliseconds',scope=small['scope'])
    ax=axs[0,1];panel(ax,'b',f"Fixed subtotal slice · H={large['H']}")
    dot_benchmark(ax,['dense','sparse'],large['runs'],'two_solve_ms',['Dense matrix','Sparse CSC'],[GREY,BLUE],format_key='matrix_format');ax.set_ylabel('Two MILP solves (ms)')
    for i,r in enumerate(large['runs']):row(rows,5,'b',r['matrix_format'],SOURCES['benchmark'],f'/fixed_subtotal_comparison/runs/{i}',repeat=r['repeat'],elapsed_ms=r['two_solve_ms'],unit='milliseconds',scope=large['scope'],U1=large['U1'],U0=large['U0'])
    ax=axs[1,0];panel(ax,'c','Constraint-matrix storage')
    for i,g in enumerate(['dense','sparse']):
        byt=large['summary'][g]['matrix_storage_bytes'];v=byt/(1024**2);ax.bar(i,v,color=GREY if i==0 else BLUE,width=.52,edgecolor=INK,linewidth=.45,hatch='//' if i==0 else '')
        ax.text(i,v+.08,f'{v:.3f}',ha='center',fontsize=6.7);row(rows,5,'c',g,SOURCES['benchmark'],'/fixed_subtotal_comparison/summary/'+g+'/matrix_storage_bytes',bytes=byt,mebibytes=v,unit='MiB',scope='constraint_matrix_only_not_process_peak_RSS')
    clean_axes(ax);ax.set_xticks([0,1],['Dense matrix','Sparse CSC']);ax.set_ylabel('Matrix storage (MiB)');ax.set_ylim(0,max(x['matrix_storage_bytes']/(1024**2) for x in large['summary'].values())*1.3);ax.set_xlim(-.6,1.6)
    ax=axs[1,1];panel(ax,'d','Matrix assembly only')
    dot_benchmark(ax,['dense','sparse'],large['runs'],'assembly_ms',['Dense matrix','Sparse CSC'],[GREY,BLUE],format_key='matrix_format');ax.set_ylabel('Assembly time (ms)')
    for i,r in enumerate(large['runs']):row(rows,5,'d',r['matrix_format'],SOURCES['benchmark'],f'/fixed_subtotal_comparison/runs/{i}',repeat=r['repeat'],elapsed_ms=r['assembly_ms'],unit='milliseconds',scope='matrix_assembly_excluding_common_exact_coefficient_build')
    fig.text(.5,.965,f"Original Round 2 benchmark · N={large['N_completed']:,} synthetic units · K={large['K_strata']} strata",ha='center',fontsize=8)
    fig.text(.5,.925,f"Fixed slice in (b–d): U1=U0={large['U1']}; {large['n_variables']:,} binary options; {large['nnz']:,} nonzeros",ha='center',fontsize=6.7)
    fig.text(.5,.095,f"Timing panels: {b['repeats']} repeats; markers are runs and horizontal bars are medians. Storage bars are matrix bytes, not process peak memory.",ha='center',fontsize=6.3)
    fig.text(.5,.064,'MILP witnesses are exactly checked; numerical optimality is not a general exact certificate. The H=500 full union was not benchmarked.',ha='center',fontsize=6.2)
    fig.text(.5,.032,f"Assembly excludes shared exact-coefficient/program construction ({large['common_exact_coefficient_and_sparse_program_build_ms']:.2f} ms once).",ha='center',fontsize=6.2)
    caption=(f"**Figure 5 | Measured computational cost with a clearly bounded optimization scope.** These are the unchanged measurements from the original Round 2 benchmark run, redrawn for Round 3 without rerunning the timing experiment. The synthetic fixture has N={large['N_completed']:,} completed units and K={large['K_strata']} strata. "
             f"(a) Full allocation-union computation at H={small['H']}: exact dynamic programming median {small['summary']['dp']['median_ms']:.3f} ms; numerical MILP median {small['summary']['milp']['median_ms']:.3f} ms. The six exact objective extrema agree on this fixture. "
             f"(b) At H={large['H']}, only the fixed U1=U0={large['U1']} slice was timed: dense and sparse two-solve medians are {large['summary']['dense']['median_two_solve_ms']:.3f} and {large['summary']['sparse']['median_two_solve_ms']:.3f} ms. "
             f"(c) Dense and sparse matrix storage is {large['summary']['dense']['matrix_storage_bytes']:,} and {large['summary']['sparse']['matrix_storage_bytes']:,} bytes; this is not process peak RSS. "
             f"(d) Median matrix assembly times are {large['summary']['dense']['median_assembly_ms']:.3f} and {large['summary']['sparse']['median_assembly_ms']:.3f} ms. All individual runs are shown. The shared exact-coefficient/program construction ({large['common_exact_coefficient_and_sparse_program_build_ms']:.3f} ms) is excluded from assembly panels. "
             'These machine-specific measurements show reduced matrix storage, not a general speed or global exactness guarantee. The H=500 full union was not run. Source environment, solver statuses and exact witness checks remain in reports/operator_c_benchmark.json; panel data and source hashes are in Fig5_values.csv and Fig5_contract.json.')
    save_figure(fig,5,out,rows,caption,['benchmark'],data,['Synthetic computation benchmark, not empirical embryos.','Original Round 2 timing measurements reused unchanged; no newly claimed run or speed improvement.','Fixed-subtotal H=500 and full-union H=20 are different optimization problems.','MILP witnesses are exactly evaluated but global exact optimality is not certified by floating-point solver status.','Matrix storage excludes process overhead and is not peak RSS.','Timing is machine-specific and includes all recorded repeats.'],plt,180,145)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,default=DEFAULT_ROOT,help='Delivery root containing verified reports/')
    parser.add_argument('--output-dir',type=Path,required=True,help='New directory for figures and contracts')
    parser.add_argument('--figures',nargs='+',type=int,choices=range(1,6),default=[1,2,3,4,5])
    args=parser.parse_args()
    chosen=sorted(set(args.figures));needed=set()
    for n in chosen:needed.update({1:['corpus'],2:['corpus'],3:['historical','all','bap1_input','selection_input'],4:['d1','d1_qualification'],5:['benchmark']}[n])
    loaded={}
    for key in sorted(needed):
        path=args.source_root/SOURCES[key]
        if not path.is_file():raise FileNotFoundError(f'Missing verified input: {SOURCES[key]}')
        loaded[key]={'data':json.loads(path.read_text(encoding='utf-8')),'sha256':sha(path)}
    if args.output_dir.exists():raise FileExistsError('Output directory must be new; frozen or previous outputs are never overwritten.')
    os.environ['SOURCE_DATE_EPOCH']='0'
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    matplotlib.rcParams.update({'font.family':'DejaVu Sans','font.size':7,'axes.labelsize':7,'xtick.labelsize':6.6,'ytick.labelsize':6.6,
        'legend.fontsize':6.5,'axes.linewidth':.6,'svg.fonttype':'none','svg.hashsalt':'GENESIS-Round3-Figures-v1','pdf.fonttype':42,'ps.fonttype':42,
        'text.usetex':False,'savefig.transparent':False,'figure.autolayout':False})
    args.output_dir.mkdir(parents=True)
    builders={1:make1,2:make2,3:make3,4:make4,5:make5}
    for n in chosen:
        if n not in builders:raise NotImplementedError(f'Figure {n} awaits the signed aggregate summary schema')
        builders[n](args.output_dir,loaded,plt);print(f'Fig{n} built',flush=True)
    caption_collection={}
    for n in chosen:
        contract=json.loads((args.output_dir/f'Fig{n}_contract.json').read_text())
        caption_collection[f'Fig{n}']={'caption_text':(args.output_dir/f'Fig{n}_caption.md').read_text().strip(),'values_csv':f'Figures/Fig{n}_values.csv','contract_json':f'Figures/Fig{n}_contract.json','sources':contract['sources']}
    dump(args.output_dir/'figure_captions.json',caption_collection)
    files=[{'path':p.name,'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(args.output_dir.iterdir()) if p.is_file()]
    manifest={'generator':'scripts/make_round2_figures.py','generator_sha256':sha(Path(__file__)),'source_date_epoch':'0','svg_hashsalt':matplotlib.rcParams['svg.hashsalt'],
              'timestamp_policy':'No creation/modification timestamps in PDF/SVG metadata; no run timestamp in any artifact.','python_version':platform.python_version(),'matplotlib_version':matplotlib.__version__,
              'figures':chosen,'sources':[{'path':SOURCES[k],'sha256':loaded[k]['sha256']} for k in sorted(loaded)],'files':files}
    dump(args.output_dir/'figure_manifest.json',manifest)


if __name__=='__main__':main()
