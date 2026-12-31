import os,json,collections
m=json.load(open("C.json"))
ids=collections.defaultdict(list);sz=collections.Counter()
for f,size in m["large"]:
 s=os.stat(f);ids[s.st_ino].append((os.path.relpath(f,"../.."),size,s.st_nlink))
for rows in sorted(ids.values(),key=lambda x:-x[0][1])[:22]: print(len(rows),rows[0])
print("uniques",len(ids),"total",sum(t[0][1] for t in ids.values())//10**9)
for rows in ids.values():
 f,s,n=rows[0]
 if n==len(rows): sz[os.sep.join(f.split(os.sep)[:2])]+=s
print([(k,round(v/1e9,2)) for k,v in sz.most_common(15)])
print(collections.Counter((os.path.basename(f),s) for f,s in m['large']).most_common(10))
