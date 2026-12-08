#!/usr/bin/env python3
"""Recompute package routing after effective source facts change; never render HTML."""
import argparse,copy,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'hotel-poster-package/scripts'))
import package_route_model as routes

def prepare(plan):
 out=copy.deepcopy(plan);changes=[]
 for m in out.get('modules',[]):
  if not m.get('package_route'):continue
  route=m['package_route'];facts=route['source_facts_v2']
  errors=routes.validate_source_facts_v2(facts)
  if errors:raise ValueError('; '.join(errors))
  chosen,errors=routes.selected_layout_v2(facts,route.get('selection_override'),{'user-current-turn','full-poster-contract'})
  if errors:raise ValueError('; '.join(errors))
  previous=m['package_family']['layout'];variant=m['package_family'].get('variant','default')
  asset=routes.registered_family_asset(chosen,variant) if variant!='default' else routes.default_family_assets(chosen)[0]
  # Read the entire selected family, not merely its filename.
  source=asset.read_text()
  for key in ('relation_signature','ranked_candidates','candidate_assessment','selected_layout'):route.pop(key,None)
  m['package_family']['layout']=chosen;m['asset']=str(asset)
  if chosen!=previous:
   for key in ('reused_classes','required_dom_chains','required_selectors','frozen_css','asset_sha256','linked_asset_sha256','allowed_css_overrides'):m.pop(key,None)
   changes.append({'module':m['id'],'before':previous,'after':chosen,'asset':str(asset),'asset_sha256':hashlib.sha256(source.encode()).hexdigest(),'action':'Read complete family; replace DOM/CSS/runtime and re-freeze before rendering'})
 out['package_revision']={'changes':changes,'requires_family_rebuild':bool(changes),'preferences':out.get('design_preferences',{}),'source':'effective source_facts_v2; derived by package route model'}
 return out

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--plan',required=True,type=Path);args=ap.parse_args();plan=prepare(json.loads(args.plan.read_text()));args.plan.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n');print(json.dumps(plan['package_revision'],ensure_ascii=False))
