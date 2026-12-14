import {loadPyodide} from './runtime/pyodide.mjs';

export async function start(){
  const base=new URL('./runtime/',import.meta.url).href;
  const py=await loadPyodide({indexURL:base});
  const names=['engine.py','workspace.py','HVAC.json','Valve.json','Elevator.json','Electrical.json','Steel.json','Pump.json','Transformer.json','Roofing.json','Refrigeration.json','contract-details.json','News.json'];
  const files=names.map(async name=>{
    const result=await fetch(new URL('./data/'+name,import.meta.url));
    if(!result.ok)throw Error('无法载入 '+name);
    py.FS.writeFile(name,await result.text());
  });
  await Promise.all([...files,py.loadPackage(['sqlite3','cryptography'])]);
  const paths=['demo.key','demo.sqlite'];
  const stored=sessionStorage.getItem('bidsight-1');
  if(stored){
    const archived=JSON.parse(stored);
    paths.forEach((name,index)=>py.FS.writeFile(name,Uint8Array.from(atob(archived[index]),letter=>letter.charCodeAt(0))));
  }
  const dispatch=py.runPython('from workspace import dispatch\ndispatch');
  return (path,body)=>{
    const result=JSON.parse(dispatch(path,JSON.stringify(body||{})));
    if(result.detail)throw new Error(result.detail);
    if(body||!stored){
      sessionStorage.setItem('bidsight-1',JSON.stringify(paths.map(name=>{
        const bytes=py.FS.readFile(name);
        let text='';
        for(let offset=0;offset<bytes.length;offset+=16384)
          text+=String.fromCharCode(...bytes.slice(offset,offset+16384));
        return btoa(text);
      })));
    }
    return result;
  };
}
