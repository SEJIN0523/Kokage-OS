"""Attribute measured archive growth; never inspect physical host hardware."""
import argparse
import collections
import json
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('directory',type=Path)
root=p.parse_args().directory
records={}
for name in ('baseline','candidate'):
    base=root/name
    groups=collections.Counter()
    files=[]
    for path in (base/'unpacked').rglob('*'):
        if not path.is_file() or path.is_symlink():continue
        rel=path.relative_to(base/'unpacked').as_posix()
        size=path.stat().st_size
        if '/fonts/' in '/'+rel:group='fonts'
        elif '/firmware/' in '/'+rel:group='firmware'
        elif '/modules/' in '/'+rel:group='kernel_modules'
        elif '/plymouth/' in '/'+rel:group='plymouth'
        else:group='other'
        groups[group]+=size
        files.append({'path':rel,'bytes':size,'group':group})
    records[name]={'iso_bytes':(base/'kokage-amd64.iso').stat().st_size,
                   'initrd_bytes':(base/'initrd.img').stat().st_size,
                   'uncompressed_groups_bytes':dict(groups),
                   'largest_files':sorted(files,key=lambda item:item['bytes'],reverse=True)[:30]}
records['scope']='Existing ISO only; compressed sizes and uncompressed files are distinct. Initrd is also inside the root filesystem; do not sum uncompressed file sizes as ISO costs.'
(root/'initrd-cost.json').write_text(json.dumps(records,indent=2)+'\n')
lines=['# Existing ISO / initramfs size analysis','',
       '| Profile | ISO bytes | Initrd bytes | Fonts unpacked | Firmware unpacked | Kernel modules unpacked |','|---|---:|---:|---:|---:|---:|']
for name in ('baseline','candidate'):
    d=records[name];g=d['uncompressed_groups_bytes']
    lines.append(f"|{name}|{d['iso_bytes']}|{d['initrd_bytes']}|{g.get('fonts',0)}|{g.get('firmware',0)}|{g.get('kernel_modules',0)}|")
lines+=['',records['scope'],'','Largest candidate files:']
for row in records['candidate']['largest_files'][:15]:lines.append(f"- {row['path']}: {row['bytes']} bytes")
(root/'initrd-cost.md').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))
