"""Build the actual single-photo inventory from explicit, visually reviewed choices.

Does not choose photos, edit source files, or silently omit unspecified rooms.
"""
import argparse,copy,hashlib,json
from pathlib import Path

def prepare(package, choices):
    out=copy.deepcopy(package);groups=out['modules']['rooms']['groups']
    if set(choices)!=set(groups):raise ValueError('Choices must cover exactly every room group')
    for name,g in groups.items():
        choice=choices[name]
        if choice.get('reviewed') is not True or not str(choice.get('reason','')).strip():
            raise ValueError(name+': actual visual review and selection reason required')
        selected=choice.get('selected');matches=[im for im in g['images'] if im['path']==selected]
        if len(matches)!=1:raise ValueError(name+': select exactly one existing source candidate')
        path=Path(selected)
        if not path.is_absolute() or not path.is_file():raise ValueError(name+': selected image must exist at an absolute path')
        if matches[0].get('orientation')!='landscape':raise ValueError(name+': canonical single room slot requires a landscape photo')
        excluded=[im for im in g['images'] if im['path']!=selected]
        old=g.get('excluded_images',[]);seen=set()
        g['excluded_images']=[]
        for im in old+excluded:
            if im['path']!=selected and im['path'] not in seen:g['excluded_images'].append(im);seen.add(im['path'])
        g['images']=matches;g['image_count']=1
        g['required_image_count']=1;g['expected_layout']='single'
        g['selection']={'visually_reviewed':True,'main_photo_path':selected,'ordered_images':[{'path':selected,'role':'main','sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'reason':choice['reason']}],'crop_review':choice.get('crop_review','复核记录未提供；入版后需目视检查')}
    required=[];excluded=[]
    for m in out['modules'].values():
        for g in m.get('groups',{}).values():
            g['image_count']=len(g.get('images',[]));required.extend(im['path'] for im in g.get('images',[]));excluded.extend(im['path'] for im in g.get('excluded_images',[]))
        m['image_count']=sum(g['image_count'] for g in m.get('groups',{}).values())
    out['image_count']=len(required)
    out['image_usage_policy']={'required_image_paths':required,'excluded_image_paths':list(dict.fromkeys(x for x in excluded if x not in required))}
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--image-package',required=True);p.add_argument('--choices',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    source=Path(a.image_package).resolve();dest=Path(a.output).resolve()
    if source==dest:p.error('Use a new output path; preserve the source candidate inventory')
    if dest.exists():p.error('Output exists; choose a new filename')
    try:result=prepare(json.loads(source.read_text()),json.loads(Path(a.choices).read_text()))
    except (ValueError,KeyError,OSError) as exc:p.exit(2,str(exc)+'\n')
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(dest)
