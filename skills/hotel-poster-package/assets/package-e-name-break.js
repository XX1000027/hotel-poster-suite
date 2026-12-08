// Preserve source text; only add the confirmed break before a parenthetical suffix.
function formatPackageENames(root=document){
 for(const name of root.querySelectorAll('.tier__name')){
  if(name.querySelector('.tier__name-suffix'))continue;
  for(const node of [...name.childNodes]){
   if(node.nodeType!==Node.TEXT_NODE)continue;
   const match=node.textContent.match(/^(.*?)([（(].*)$/s);
   if(!match)continue;
   const suffix=document.createElement('span');suffix.className='tier__name-suffix';suffix.textContent=match[2];
   node.replaceWith(document.createTextNode(match[1]),suffix);
  }
 }
}
formatPackageENames();
