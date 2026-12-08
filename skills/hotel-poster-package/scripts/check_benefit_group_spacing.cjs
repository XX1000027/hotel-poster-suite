/* PACKAGE-BENEFIT-GROUP-SPACING-043: execute in browser after fonts.ready. */
function inspectBenefitGroupSpacing(root=document,expected=null){
 const reports=[];
 for(const parent of root.querySelectorAll('[data-package-role="benefits"]')){
  const cs=getComputedStyle(parent),items=[...parent.children].filter(n=>getComputedStyle(n).display!=='none'&&n.getBoundingClientRect().height>0);
  if(!['flex','inline-flex'].includes(cs.display)||cs.flexDirection!=='column'){reports.push({status:'needs-review',reason:'Inspect this family layout separately'});continue}
  const gap=parseFloat(cs.rowGap)||0,target=expected===null?gap:expected,errors=[];
  for(let i=1;i<items.length;i++){
   const prev=items[i-1],next=items[i],a=getComputedStyle(prev),b=getComputedStyle(next);
   const margins=(parseFloat(a.marginBottom)||0)+(parseFloat(b.marginTop)||0),actual=next.getBoundingClientRect().top-prev.getBoundingClientRect().bottom;
   if(gap>0&&Math.abs(margins)>.5)errors.push({kind:'duplicate-spacing',gap,margins,actual});
   if(Math.abs(actual-target)>1)errors.push({kind:'actual-gap-mismatch',target,actual});
  }
  reports.push({status:errors.length?'failed':'passed',gap,target,errors});
 }
 return reports.length?reports:[{status:'not-applicable'}];
}
if(typeof module!=='undefined')module.exports=inspectBenefitGroupSpacing;
