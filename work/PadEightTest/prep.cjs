const fs=require('node:fs')
for (let name of ['Launcher.ps1','test.cmd','Route.txt','Smoke.ps1','Verify.ps1','pack.cjs','test.cjs','Engine.ps1','test.cpp','pad_six.h']){
 let s=fs.readFileSync('../PadSixTest/'+name,'utf8').replaceAll('pad_six','pad_eight').replace('6 icons, 8 slots','8 icons, 10 slots').replace('all 8 slots','all 10 slots').replace('Six icons','Eight icons').replace('tiles(6*bytes)','tiles(8*bytes)')
 if(name==='pack.cjs')s=s.replace('const entries=[', "const entries=[\n  ['Aide','PadEightTest/Aide-HD',[5]],\n  ['Medallium','PadEightTest/Medallium-HD',[6]],")
 if(name==='test.cjs')s=s.replace('new Map([',"new Map([[5,'PadEightTest/Aide-HD'],[6,'PadEightTest/Medallium-HD'],")
 fs.writeFileSync(name.replace('pad_six','pad_eight'),s)
}
