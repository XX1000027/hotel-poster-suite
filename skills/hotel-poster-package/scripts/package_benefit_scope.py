"""PACKAGE-BENEFIT-SCOPE-040: compare rendered benefits with source facts, not price count."""
from html.parser import HTMLParser
import json
from pathlib import Path

def compact(x):
    return ''.join(str(x).split()).replace('（','(').replace('）',')')
def label(item):
    return item if isinstance(item,str) else item.get('label',item.get('text',item.get('evidence_quote','')))
class Carriers(HTMLParser):
    def __init__(self):
        super().__init__();self.stack=[];self.items=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);entry={'tag':tag,'attrs':a,'text':[],'parents':[x['attrs'] for x in self.stack]}
        if a.get('data-package-role')=='benefits':self.items.append(entry)
        if tag not in {'img','br','hr','meta','link','input','source','wbr'}:self.stack.append(entry)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i]['tag']==tag:del self.stack[i:];break
    def handle_data(self,data):
        for e in self.stack:
            if e in self.items:e['text'].append(data)

def validate_benefit_scope(html,facts):
    parser=Carriers();parser.feed(html);carriers=parser.items;b=facts.get('benefits',{});scope=b.get('scope');errors=[]
    def fail(s):errors.append('PACKAGE-BENEFIT-SCOPE-040: '+s)
    def text(c):return compact(''.join(c['text']))
    if scope=='shared_all':
        if len(carriers)!=1:fail('共同权益必须统一展示一次，不能按价格档重复或漏掉。')
        for item in b.get('shared_items',b.get('items',[])):
            val=compact(label(item))
            if val and sum(val in text(c) for c in carriers)!=1:fail('共同权益缺失或重复：'+label(item))
    elif scope in {'per_package_group','per_price','per_room_group','mixed'}:
        bindings=b.get('bindings',[])
        if not bindings:fail('专属权益缺少来源绑定，无法核对归属。')
        for binding in bindings:
            refs=set(binding.get('package_group_refs',[])+binding.get('price_refs',[])+binding.get('room_group_refs',[]))
            matching=[]
            for c in carriers:
                declared=set()
                for a in c['parents']+[c['attrs']]:
                    for key in ['data-package-group','data-package-group-refs','data-price-refs','data-room-group-refs']:declared.update(a.get(key,'').split())
                if refs and refs<=declared:matching.append(c)
            for item in binding.get('items',[]):
                val=compact(label(item))
                if val and not any(val in text(c) for c in matching):fail('专属权益未出现在对应来源组：'+label(item))
        if scope=='mixed':
            shared=[c for c in carriers if c['attrs'].get('data-benefit-scope')=='shared_all']
            for item in b.get('shared_items',[]):
                val=compact(label(item))
                if val and sum(val in text(c) for c in shared)!=1:fail('混合权益中的共同项目缺失或重复：'+label(item))
    return errors

def validate_project_benefit_scope(html,path):
    plan=Path(path).parent/'asset-plan.json'
    if not plan.exists():return []
    d=json.loads(plan.read_text());facts=[]
    for m in d.get('modules',[]):
        f=m.get('package_route',{}).get('source_facts_v2')
        if f and f not in facts:facts.append(f)
    # Multiple independent source contracts require explicit container scoping.
    if len(facts)>1:return ['PACKAGE-BENEFIT-SCOPE-040: 多份独立套餐合同需逐模块验证，不能合并推断。']
    return validate_benefit_scope(html,facts[0]) if facts else []
