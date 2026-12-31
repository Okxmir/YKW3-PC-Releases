from pathlib import Path
import json,urllib.request as u,concurrent.futures as f
def query(name):
 data=json.load(u.urlopen('https://pypi.org/pypi/'+name+'/json'))
 wheel=next(i for i in data['urls'] if i['filename'].endswith(('cp314-cp314-win_amd64.whl','py3-none-any.whl','abi3-win_amd64.whl')) and 'cp315-' not in i['filename'] and not i['yanked'])
 print(name,wheel['filename'],wheel['size'],data['info']['requires_dist'][:6] if data['info']['requires_dist'] else '')
 return 'dml_'+name.replace('-','_'),[wheel['url'],wheel['digests']['sha256'],wheel['size']]
with f.ThreadPoolExecutor(5) as pool:
 dml=dict(pool.map(query,'onnxruntime-directml onnx protobuf packaging flatbuffers ml_dtypes'.split()))
print(sum(d[2] for d in dml.values()))
Path('directml.json').write_text(json.dumps(dml,indent=2))

