from pathlib import Path
for label,p in [('Reference','../Release133/gpu.cpp'),('Optimized','gpu.cpp')]:
 s=Path(p).read_text(encoding="utf-8")
 a='    SDL_SubmitGPUCommandBuffer(cmd);\n    batch.clear();'
 assert s.count(a)==1
 s=s.replace(a,'''    // Diagnostic build only. Measure matched 3D batches from submission to completion.
    if(interp_this && batch.size()>25 && batch.front().color->height==400 &&
        std::getenv("YKW3_TEST_DATA")){
        auto start=now_ns();
        auto fence=SDL_SubmitGPUCommandBufferAndAcquireFence(cmd);
        if(fence && SDL_WaitForGPUFences(dev,true,&fence,1)){
            auto end=now_ns();
            static FILE* trace=std::fopen("batches.tsv","wb");
            if(trace)std::fprintf(trace,"%llu %zu %zu %u %u %lld\\n",(unsigned long long)use_clock,batch.size(),vertices.size(),batch.front().color->tw,batch.front().color->th,(long long)(end-start));
        }
        if(fence)SDL_ReleaseGPUFence(dev,fence);
    }else SDL_SubmitGPUCommandBuffer(cmd);
    batch.clear();''')
 Path(label+'.cpp').write_text(s,encoding="utf8")

