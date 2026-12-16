"""Official ModelScope fallback, verified against the exact Hugging Face revision."""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone
import hashlib,json,os,shutil,time,urllib.request,urllib.parse,fcntl
from pathlib import Path
from b2d.fetch import destination,write_json,sha256,retry
MIRRORS={'Bench2Dex/Assets':'datasets/Bench2Dex/Bench2Dex','Bench2Dex/teleopdata':'datasets/Bench2Dex/teleopdata','Bench2Dex/policy_ckpt':'models/Bench2Dex/New_Policy'}


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--fetch',action='store_true');p.add_argument('--workers',type=int,default=12);a=p.parse_args()
 if not 1<=a.workers<=16:p.error('workers must be 1..16')
 root=a.root.resolve();root.mkdir(parents=True,exist_ok=True)
 guard=(root/('.mirror-'+hashlib.sha256(str(a.manifest.resolve()).encode()).hexdigest()[:16]+'.lock')).open('a')
 fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
 data=json.loads(a.manifest.read_text());cache=a.manifest.with_suffix('.mirror.json')
 if cache.exists():records=json.loads(cache.read_text())['files']
 else:
  from huggingface_hub import HfApi
  api=HfApi(token=False);records=[];jobs=[]
  for repo in sorted({r[0] for r in data['files']}):
   rows=[r for r in data['files'] if r[0]==repo]
   for offset in range(0,len(rows),500):jobs.append((repo,rows[offset:offset+500]))
  def meta(job):
   repo,rows=job
   items=retry(lambda:api.get_paths_info(repo_id=repo,paths=[r[3] for r in rows],repo_type=rows[0][1],revision=data['revisions'][repo]))
   lookup={x.path:x for x in items};out=[]
   for row in rows:
    item=lookup[row[3]];lfs=getattr(item,'lfs',None)
    digest=(lfs.get('sha256') if isinstance(lfs,dict) else getattr(lfs,'sha256',None)) if lfs else None
    if item.size!=row[4]:raise ValueError(f'Pinned inventory size changed: {row[3]}')
    out.append({'repo':repo,'kind':row[1],'local':row[2],'path':row[3],'bytes':row[4],'revision':data['revisions'][repo],'sha256':digest,'git_blob':item.blob_id})
   return out
  with ThreadPoolExecutor(max_workers=4) as pool:
   for batch in pool.map(meta,jobs):records.extend(batch);print('Pinned metadata',len(records),flush=True)
  write_json(cache,{'files':records,'source':'Official mirrors listed in pinned upstream README; byte identity checked against HF LFS SHA256 or Git blob SHA1'})
 missing=sum(x['bytes'] for x in records if not destination(root,x['local'],x['path']).is_file())
 print(f'Mirror plan: {len(records)} selected files, {missing/1e9:.3f} GB missing',flush=True)
 if not a.fetch:return
 if missing+30e9>shutil.disk_usage(root).free:raise RuntimeError('Insufficient free disk including 30GB reserve')
 def matches(path,row):
  if not path.is_file() or path.stat().st_size!=row['bytes']:return False
  if row['sha256']:return sha256(path)==row['sha256']
  h=hashlib.sha1(f"blob {row['bytes']}\0".encode())
  with path.open('rb') as stream:
   for chunk in iter(lambda:stream.read(8*1024*1024),b''):h.update(chunk)
  return h.hexdigest()==row['git_blob']
 def transfer(row):
  path=destination(root,row['local'],row['path']);path.parent.mkdir(parents=True,exist_ok=True)
  url='https://modelscope.cn/'+MIRRORS[row['repo']]+'/resolve/master/'+urllib.parse.quote(row['path'],safe='/')
  if not matches(path,row):
   part=path.with_name(path.name+'.modelscope.part')
   if not part.exists() and row['sha256']:
    hfdir=root/row['local']/'.cache/huggingface/download'/Path(row['path']).parent
    candidates=list(hfdir.glob('*.'+row['sha256']+'.incomplete')) if hfdir.exists() else []
    if candidates and candidates[0].stat().st_size<row['bytes']:shutil.copyfile(candidates[0],part)
   def download():
    offset=part.stat().st_size if part.exists() else 0
    if offset==row['bytes']:
     if matches(part,row):return
     raise IOError('Existing partial checksum mismatch; preserve for diagnosis: '+str(part))
    req=urllib.request.Request(url,headers={'Range':f'bytes={offset}-','User-Agent':'bench-infrastructure/0.1'})
    with urllib.request.urlopen(req,timeout=60) as response:
     if response.status==206:
      if not response.headers.get('Content-Range','').startswith(f'bytes {offset}-'):raise IOError('Unexpected resumed byte range')
      mode='ab' if offset else 'wb'
     elif response.status==200:mode='wb'
     else:raise IOError(f'Unexpected HTTP status {response.status}')
     with part.open(mode) as out:
      for chunk in iter(lambda:response.read(1024*1024),b''):out.write(chunk)
    if not matches(part,row):raise IOError('Mirror content differs from pinned HF revision: '+row['path'])
   retry(download)
   part.replace(path)
  return {**row,'sha256':sha256(path),'mirror_url':url,'mirror_revision':'master, content-pinned by HF hash','checked_at':datetime.now(timezone.utc).isoformat()}
 with ThreadPoolExecutor(max_workers=a.workers) as pool,(root/'mirror_downloads.jsonl').open('a') as ledger:
  future={pool.submit(transfer,row):row for row in records}
  for n,item in enumerate(as_completed(future),1):
   result=item.result();ledger.write(json.dumps(result)+'\n');ledger.flush()
   if n%100==0 or len(records)<20:print(f'VERIFIED {n}/{len(records)} {result["path"]}',flush=True)
 print('ALL MIRROR FILES VERIFIED against pinned HF contents',flush=True)
if __name__=='__main__':main()
