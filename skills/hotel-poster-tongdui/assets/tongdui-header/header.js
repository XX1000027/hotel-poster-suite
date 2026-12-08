/* Number stores once in final DOM order, across exchange groups. */
function numberTongduiStoreHeaders(root=document){
  const headers=root.querySelectorAll('[data-tongdui-header="ruiyi-numbered"] .td-store-header[data-store-id]');
  headers.forEach((header,index)=>{
    const label=String(index+1).padStart(2,'0');
    header.dataset.storeNumber=label;
    const svg=header.querySelector('.td-store-header__number');
    const gradient=svg.querySelector('linearGradient');
    gradient.id=`td-number-gradient-${index+1}`;
    svg.querySelectorAll('[data-number-ink]').forEach(node=>node.setAttribute('fill',`url(#${gradient.id})`));
    svg.querySelector('[data-number-text]').textContent=label;
    svg.querySelector('[data-number-text]').style.display=index===0?'none':'';
    svg.querySelector('[data-number-first]').style.display=index===0?'':'none';
  });
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',()=>numberTongduiStoreHeaders());
else numberTongduiStoreHeaders();
