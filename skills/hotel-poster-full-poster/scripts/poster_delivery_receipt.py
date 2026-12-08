"""Technical PNG delivery checks. Full Harness results remain diagnostics.

No report is rewritten and no validation is labelled passed by this module.
"""
import hashlib
import json
import struct
import zlib
from pathlib import Path

def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def png_dimensions(data):
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('invalid PNG signature')
    pos=8; chunks=[]; size=None; compressed=[]; ended=False
    while pos < len(data):
        if pos+12>len(data):raise ValueError('truncated PNG chunk')
        n=struct.unpack('>I',data[pos:pos+4])[0];tag=data[pos+4:pos+8]
        end=pos+12+n
        if end>len(data):raise ValueError('truncated PNG data')
        body=data[pos+8:pos+8+n];crc=struct.unpack('>I',data[pos+8+n:end])[0]
        if zlib.crc32(tag+body)&0xffffffff != crc:raise ValueError('PNG CRC mismatch')
        if not chunks and tag!=b'IHDR':raise ValueError('missing PNG IHDR')
        if tag==b'IHDR':
            if size is not None or n!=13:raise ValueError('invalid PNG IHDR')
            width,height,depth,color,comp,filt,interlace=struct.unpack('>IIBBBBB',body)
            if not width or not height or depth!=8 or color not in (2,6) or (comp,filt,interlace)!=(0,0,0):
                raise ValueError('unsupported capture PNG format')
            size=(width,height);channels=3 if color==2 else 4
        if tag==b'IDAT':compressed.append(body)
        chunks.append(tag);pos=end
        if tag==b'IEND':
            if n or pos!=len(data):raise ValueError('invalid PNG ending')
            ended=True;break
    if not ended or not compressed or size is None:raise ValueError('incomplete PNG')
    expected=(size[0]*channels+1)*size[1]
    decoder=zlib.decompressobj();raw=decoder.decompress(b''.join(compressed),expected+1)
    if len(raw)!=expected or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError('PNG pixel stream length mismatch')
    stride=size[0]*channels+1
    if any(raw[i]>4 for i in range(0,len(raw),stride)):raise ValueError('invalid PNG row filter')
    return size

def delivery_errors(png, expected_html=None):
    png=Path(png).resolve();errors=[]
    try:
        r=json.loads(Path(str(png)+'.delivery.json').read_text())
        proof=json.loads(Path(str(png)+'.provenance.json').read_text())
        if r.get('version')!=2 or r.get('mode')!='export-only' or r.get('deliveryStatus')!='ready' or r.get('capture',{}).get('status')!='passed':
            return ['No ready delivery receipt from deliver_poster.cjs']
        if proof.get('version')!=1 or proof.get('status')!='captured' or proof.get('selector')!='.poster':
            return ['Invalid poster capture provenance']
        html=Path(proof['html']['path']).resolve()
        if expected_html is not None and html!=Path(expected_html).resolve():errors.append('Captured HTML path differs')
        for name,path in [('html',html),('png',png)]:
            for record in (r[name],proof[name]):
                if Path(record['path']).resolve()!=path or record.get('sha256')!=_sha(path):errors.append(name+' changed since capture; re-export')
        resources=proof.get('resources')
        if not isinstance(resources,list) or not resources:errors.append('Missing captured resource evidence')
        else:
            if str(html) not in {str(Path(x['path']).resolve()) for x in resources}:errors.append('HTML missing from captured resources')
            for item in resources:
                if _sha(item['path'])!=item.get('sha256'):errors.append('Captured resource changed: '+item['path'])
        size=png_dimensions(png.read_bytes());capture=proof['capture']
        if size[0]!=790 or size!=(r['png']['width'],r['png']['height']) or abs(size[1]-capture['height'])>1 or abs(size[0]-capture['width'])>.1:
            errors.append('PNG dimensions differ from captured poster')
    except (OSError,ValueError,TypeError,KeyError,AttributeError,struct.error,zlib.error) as exc:
        errors.append('Delivery evidence unavailable or invalid: '+str(exc))
    return list(dict.fromkeys(errors))
