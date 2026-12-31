from pathlib import Path
src=Path('../Release128/sdl.cpp').read_bytes()
def replace(a,b):
    global src
    assert src.count(a.encode())==1,a
    src=src.replace(a.encode(),b.replace('\n','\r\n').encode())
replace('    Uint64 lastPresent=0;', '''    Uint64 lastPresent=0;
    const bool measurePacing=test && std::getenv("YKW3_TEST_PACING");
    std::ofstream paceTrace;
    if(measurePacing) paceTrace.open(platform::data_dir()/"presents.tsv");''')
replace('        if (test) SDL_Delay(2);',r'''        if(measurePacing){
            paceTrace<<SDL_GetTicksNS()<<'\t'<<frame<<'\t'<<presented<<'\n';
            if((frame & 31)==0)paceTrace.flush();
        }else if(test) SDL_Delay(2);''')
Path('Before/sdl.cpp').write_bytes(src)
