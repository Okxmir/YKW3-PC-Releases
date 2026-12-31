import os,collections,json,sys
root=os.path.abspath(sys.argv[1])
dirs={};links=[];large=[];errors=[]
def scan(folder,depth):
    size=count=0
    try:
        with os.scandir(folder) as it:
            for f in it:
                st=f.stat(follow_symlinks=False)
                if st.st_file_attributes&1024:
                    links.append((f.path,os.readlink(f.path) if os.path.islink(f.path) or os.path.isjunction(f.path) else "reparse"))
                elif f.is_dir(follow_symlinks=False):
                    a,b=scan(f.path,depth+1)
                    size+=a;count+=b
                else:
                    count+=1;size+=st.st_size
                    if st.st_size>=100_000_000:large.append((f.path,st.st_size))
    except OSError as e: errors.append(str(e))
    if depth<5 or size>1000000000:dirs[os.path.relpath(folder,root)]=(size,count)
    return size,count
scan(root,0)
json.dump(dict(dirs=dirs,links=links,large=large,errors=errors),open(sys.argv[2],"w"))
for k,(s,n) in sorted(dirs.items(),key=lambda x:-x[1][0]):
    if s>=1e9 and k.count(os.sep)<2: print(round(s/1e9,1),n,k)
print(len(links),len(errors))
