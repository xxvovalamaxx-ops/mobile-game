const fs=require('fs'); for (const d of ['blind','blindkey','blind2','blind2key']) fs.mkdirSync('out/'+d,{recursive:true}); const { Lives } = require('../lives.js');
const plain=x=>x.fact!=='neighbour'&&!/^(Table laid|Empty hook|\d+ cups|One cup)/.test(x.what);
for (const [who,s0,nreal] of [['a',71],['b',9104]].map(x=>x)) {
  const r=Lives.rng(s0); const homes=[]; for(let i=0;i<14;i++) homes.push(...Lives.build(s0*100+i,3).flats);
  const use=r.shuffle(homes.filter(f=>f.finds.filter(plain).length>=8)); const chosen=use.slice(0,12), rest=use.slice(12);
  const kinds=chosen.map(()=>r.chance(.5)?1:0); let text='', key=[]; 
  chosen.forEach((f,i)=>{ let L=f.finds.filter(plain);
    if(!kinds[i]) { const from=r.shuffle(rest), seen=new Set(); let k=0; L=L.map(x=>{ for(;k<from.length*3;){ const g=from[k++%from.length]; const c=g.finds.filter(y=>plain(y)&&y.fact===x.fact&&!seen.has(y.what)); if(c.length){const y=r.pick(c);seen.add(y.what);return y;} } return x; }); }
    L=r.shuffle(L).slice(0,10);
    if(new Set(L.map(x=>x.what)).size!==L.length) console.log('dup',who,i+1,kinds[i]);
    text+=`\nLIST ${i+1}\n`+L.map(x=>`- ${x.what} (${{living:'living room',bed:'bedroom',bath:'bathroom',child:'child\'s room'}[x.room]||x.room}, ${x.place})`).join('\n')+'\n'; key.push(kinds[i]?'real: '+Lives.line(f):'shuffled'); });
  fs.mkdirSync('../blind2',{recursive:true});fs.mkdirSync('../blind2key',{recursive:true});
  fs.writeFileSync('out/blind2/'+who+'.txt',text); fs.writeFileSync('out/blind2key/'+who+'.txt',key.map((k,i)=>(i+1)+' '+k).join('\n'));
}
